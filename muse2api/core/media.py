"""Media asset validation and SQLite Media Library store."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiosqlite

from muse2api.db import Database


def validate_media_payload(data: bytes, expected_kind: str) -> None:
    """Validate that downloaded/generated binary media is non-empty and matches magic bytes."""
    if not data or len(data) < 16:
        raise ValueError(f"Dữ liệu {expected_kind} rỗng hoặc không hợp lệ.")
    if expected_kind == "image":
        if not (
            data.startswith(b"\x89PNG")
            or data.startswith(b"\xff\xd8\xff")
            or data.startswith(b"RIFF")
            or data.startswith(b"GIF8")
        ):
            raise ValueError("Payload không phải định dạng ảnh hợp lệ (PNG/JPEG/WEBP/GIF).")
    elif expected_kind == "video":
        if b"ftyp" not in data[:64] and not data.startswith(b"\x1a\x45\xdf\xa3"):
            raise ValueError("Payload video không phải định dạng MP4/WebM hợp lệ.")
    elif expected_kind == "audio":
        if not (data.startswith(b"RIFF") or data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3")):
            raise ValueError("Payload audio không phải định dạng WAV/MP3 hợp lệ.")


class MediaStore:
    """Persists and queries generated media assets in SQLite."""

    def __init__(self, db: Database, media_dir: Path) -> None:
        self.db = db
        self.media_dir = media_dir
        self.media_dir.mkdir(parents=True, exist_ok=True)

    async def save_bytes(
        self,
        *,
        data: bytes,
        ext: str,
        asset_type: str,
        provider: str,
        prompt: str | None = None,
        negative_prompt: str | None = None,
        aspect_ratio: str | None = None,
        duration_s: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        validate_media_payload(data, asset_type if asset_type in ("image", "video", "audio") else "other")
        asset_id = uuid.uuid4().hex[:12]
        filename = f"{asset_id}.{ext.lstrip('.')}"
        out_path = self.media_dir / filename
        out_path.write_bytes(data)

        now = datetime.now(timezone.utc).isoformat()
        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO media_assets (
                    asset_id, asset_type, file_path, prompt, negative_prompt,
                    aspect_ratio, provider, duration_s, metadata_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    asset_id,
                    asset_type,
                    filename,
                    prompt,
                    negative_prompt,
                    aspect_ratio,
                    provider,
                    duration_s,
                    json.dumps(metadata or {}, ensure_ascii=False),
                    now,
                ),
            )
            await conn.commit()

        return {
            "asset_id": asset_id,
            "asset_type": asset_type,
            "file_path": filename,
            "url": f"/v1/media/{filename}",
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "provider": provider,
            "duration_s": duration_s,
            "created_at": now,
        }

    async def list_assets(self, asset_type: str | None = None, query: str | None = None, limit: int = 60) -> list[dict[str, Any]]:
        sql = "SELECT * FROM media_assets"
        clauses: list[str] = []
        params: list[Any] = []
        if asset_type:
            clauses.append("asset_type = ?")
            params.append(asset_type)
        if query:
            clauses.append("(prompt LIKE ? OR provider LIKE ?)")
            params.extend([f"%{query}%", f"%{query}%"])
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute(sql, params)
            rows = await cur.fetchall()
            items = []
            for r in rows:
                d = dict(r)
                d["url"] = f"/v1/media/{d['file_path']}"
                items.append(d)
            return items

    async def get_asset(self, asset_id: str) -> dict[str, Any] | None:
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute("SELECT * FROM media_assets WHERE asset_id = ?", (asset_id,))
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["url"] = f"/v1/media/{d['file_path']}"
            return d

    async def delete_asset(self, asset_id: str) -> bool:
        asset = await self.get_asset(asset_id)
        if not asset:
            return False
        file_path = self.media_dir / asset["file_path"]
        if file_path.exists():
            file_path.unlink()
        async with self.db.connect() as conn:
            cur = await conn.execute("DELETE FROM media_assets WHERE asset_id = ?", (asset_id,))
            await conn.commit()
            return cur.rowcount > 0
