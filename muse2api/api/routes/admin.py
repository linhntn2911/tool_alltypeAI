"""Admin utility routes: Chrome extension download & task cancellation."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

router = APIRouter(prefix="/admin", tags=["admin"])

EXT_DIR = Path(__file__).resolve().parents[2] / "web" / "extension"


@router.get("/extension.zip")
async def download_extension_zip() -> Response:
    """Package the Chrome Extension directory into an in-memory ZIP archive."""
    if not EXT_DIR.exists():
        raise HTTPException(status_code=404, detail="Extension directory missing")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(EXT_DIR.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, arcname=file_path.relative_to(EXT_DIR))
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=tk-studio-cookie-extension.zip"},
    )


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str, request: Request) -> dict[str, object]:
    cancelled = await request.app.state.task_manager.cancel_task(task_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Task not found or already finished")
    return {"ok": True, "task_id": task_id, "status": "cancelled"}
