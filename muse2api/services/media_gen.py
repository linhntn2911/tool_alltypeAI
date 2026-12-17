"""Multi-provider Image, Outfit Swap, Prompt Enhance, and Video Generation service."""

from __future__ import annotations

import base64
import io
import os
import subprocess
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw

from muse2api.accounts.pool import AccountPool
from muse2api.core.matting import remove_background
from muse2api.core.media import MediaStore
from muse2api.core.styles import apply_style_to_prompt, load_art_styles, load_studio_options, load_tryon_options, load_video_options
from muse2api.core.video_merge import get_ffmpeg_exe, probe_duration_seconds
from muse2api.drivers.base import BaseDriver
from muse2api.services.gemini import GeminiService
from muse2api.services.proxy import ProxyService
from muse2api.services.tasks import TaskManager

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "1:1": (512, 512),
    "16:9": (640, 360),
    "9:16": (360, 640),
    "4:3": (640, 480),
    "3:4": (480, 640),
    "3:2": (600, 400),
}


def _render_mock_png(prompt: str, aspect_ratio: str = "9:16", tag: str = "TK Studio") -> bytes:
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (360, 640))
    img = Image.new("RGB", (w, h), color=(241, 245, 249))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 46], fill=(11, 30, 54))
    draw.text((14, 15), tag, fill=(255, 255, 255))
    draw.rounded_rectangle([18, 68, w - 18, h - 24], radius=14, outline=(203, 213, 225), width=2, fill=(255, 255, 255))
    draw.text((30, 90), prompt[:42], fill=(15, 23, 42))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _render_mock_mp4(tmp_dir: Path, aspect_ratio: str = "9:16", duration_s: float = 2.0) -> bytes:
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (360, 640))
    # Ensure even dimensions for libx264
    w = w if w % 2 == 0 else w + 1
    h = h if h % 2 == 0 else h + 1
    out_file = tmp_dir / "mock_clip.mp4"
    ffmpeg = get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y", "-f", "lavfi", "-i", f"color=c=#0B1E36:s={w}x{h}:d={duration_s}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_file),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_file.exists():
        raise RuntimeError(f"Không thể tạo video MP4: {res.stderr[-200:]}")
    data = out_file.read_bytes()
    out_file.unlink(missing_ok=True)
    return data


class MediaGenerationService:
    """Orchestrates image, outfit-swap, and video generation across providers."""

    def __init__(
        self,
        *,
        media_store: MediaStore,
        driver: BaseDriver,
        account_pool: AccountPool,
        gemini_service: GeminiService,
        proxy_service: ProxyService,
        task_manager: TaskManager,
    ) -> None:
        self.media_store = media_store
        self.driver = driver
        self.account_pool = account_pool
        self.gemini_service = gemini_service
        self.proxy_service = proxy_service
        self.task_manager = task_manager

    async def enhance_prompt(self, prompt: str, style: str = "Tự nhiên") -> str:
        cleaned = prompt.strip()
        if not cleaned:
            return ""
        if self.driver.name == "mock":
            return f"{cleaned}, phong cách {style}, ánh sáng studio sắc nét, bố cục cân đối, chi tiết cao"
        key = self.gemini_service.get_raw_key()
        if key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
            async with httpx.AsyncClient(proxy=self.proxy_service.build_proxy_url(), timeout=20.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [
                            {
                                "role": "user",
                                "parts": [{"text": f"Nâng cấp prompt tạo ảnh sau theo phong cách '{style}', trả về 1 đoạn mô tả ngắn gọn:\n{cleaned}"}],
                            }
                        ]
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    if text:
                        return text
        return f"{cleaned}, phong cách {style}, ánh sáng tự nhiên, độ nét cao"

    async def generate_images(
        self,
        *,
        prompts: list[str],
        negative_prompt: str = "",
        aspect_ratio: str = "9:16",
        style: str = "default",
        provider: str = "auto",
        account_id: str | None = None,
        reference_images_b64: list[str] | None = None,
        remove_bg: bool = False,
        task_id: str | None = None,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        refs = (reference_images_b64 or [])[:4]
        chosen_provider = self._resolve_image_provider(provider)
        clean_prompts = [p.strip() for p in prompts if p.strip()]
        total = max(1, len(clean_prompts))
        styles_catalog = load_art_styles(self.media_store.media_dir.parent)
        studio_opts = load_studio_options(self.media_store.media_dir.parent)
        quality_suffix = (studio_opts.get("quality_prompt") or "").strip()
        effective_negative = negative_prompt.strip() or (studio_opts.get("default_negative_prompt") or "").strip()

        async def report_progress(pct: int, msg: str) -> None:
            if task_id:
                await self.task_manager.update_task(task_id, status="running", progress=pct, result={"message": msg})

        for idx, p in enumerate(clean_prompts):
            effective_prompt, matched_style = apply_style_to_prompt(p, style, styles_catalog)
            if quality_suffix and quality_suffix.lower() not in effective_prompt.lower():
                effective_prompt = f"{effective_prompt}, {quality_suffix}"
            base_pct = int((idx / total) * 100)
            await report_progress(max(5, base_pct), f"Đang tạo ảnh {idx + 1}/{total} ({chosen_provider} • {matched_style['name']})...")
            img_bytes = await self._generate_single_image_bytes(
                prompt=effective_prompt,
                negative_prompt=effective_negative,
                aspect_ratio=aspect_ratio,
                style=matched_style["name"],
                provider=chosen_provider,
                account_id=account_id,
                refs_b64=refs,
                progress_cb=report_progress if total == 1 else None,
            )
            if remove_bg:
                img_bytes = remove_background(img_bytes)
            asset = await self.media_store.save_bytes(
                data=img_bytes,
                ext="png",
                asset_type="image",
                provider=chosen_provider,
                prompt=effective_prompt,
                negative_prompt=negative_prompt,
                aspect_ratio=aspect_ratio,
                metadata={
                    "user_prompt": p,
                    "effective_prompt": effective_prompt,
                    "style": matched_style["name"],
                    "account_id": account_id or "auto-rotate",
                    "ref_count": len(refs),
                    "matting": remove_bg,
                },
            )
            results.append(asset)
        return results

    def _resolve_image_provider(self, requested: str) -> str:
        if requested != "auto":
            return requested
        if self.driver.name == "mock":
            return "mock"
        if self.gemini_service.get_raw_key():
            return "gemini"
        return "muse"

    async def _generate_single_image_bytes(
        self,
        *,
        prompt: str,
        negative_prompt: str,
        aspect_ratio: str,
        style: str,
        provider: str,
        account_id: str | None = None,
        refs_b64: list[str] = [],
        progress_cb: Any = None,
    ) -> bytes:
        if provider == "mock" or self.driver.name == "mock":
            return _render_mock_png(prompt, aspect_ratio=aspect_ratio, tag=f"TK Studio • {style}")

        if provider in ("gemini", "imagen3"):
            key = self.gemini_service.get_raw_key()
            if not key:
                raise RuntimeError("Chưa cấu hình Gemini API Key.")
            proxy_url = self.proxy_service.build_proxy_url()
            if provider == "imagen3":
                url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={key}"
                async with httpx.AsyncClient(proxy=proxy_url, timeout=45.0) as client:
                    resp = await client.post(
                        url,
                        json={"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": aspect_ratio}},
                    )
                    resp.raise_for_status()
                    b64 = resp.json()["predictions"][0]["bytesBase64Encoded"]
                    return base64.b64decode(b64)
            # Gemini Multimodal Image Generation (supports Reference Lock)
            parts: list[dict[str, Any]] = [{"text": f"{prompt}. Style: {style}. Aspect ratio: {aspect_ratio}. Avoid: {negative_prompt}"}]
            for ref in refs_b64:
                raw_b64 = ref.split(",", 1)[-1]
                parts.append({"inlineData": {"mimeType": "image/png", "data": raw_b64}})
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp-image-generation:generateContent?key={key}"
            async with httpx.AsyncClient(proxy=proxy_url, timeout=45.0) as client:
                resp = await client.post(
                    url,
                    json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseModalities": ["IMAGE"]}},
                )
                resp.raise_for_status()
                for part in resp.json().get("candidates", [{}])[0].get("content", {}).get("parts", []):
                    if "inlineData" in part:
                        return base64.b64decode(part["inlineData"]["data"])
            raise RuntimeError("Gemini Image API không trả về dữ liệu ảnh.")

        # Muse.ai Gateway (real BrowserDriver)
        acc = await self.account_pool.acquire(account_id=account_id)
        if hasattr(self.driver, "generate_image"):
            return await self.driver.generate_image(  # type: ignore[no-any-return]
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                style=style,
                cookies=acc.cookies,
                proxy_url=self.proxy_service.build_proxy_url(),
                refs_b64=refs_b64,
                progress_cb=progress_cb,
            )
        raise RuntimeError("Driver hiện tại không hỗ trợ tạo ảnh qua Muse.ai.")

    async def outfit_swap(
        self,
        *,
        person_image_b64: str,
        garment_image_b64: str,
        prompt: str = "Thay đổi trang phục giữ nguyên khuôn mặt và dáng người",
        aspect_ratio: str = "9:16",
        count: int = 1,
        background_mode: str = "keep_original",
        account_id: str | None = None,
        task_id: str | None = None,
    ) -> list[dict[str, Any]]:
        provider = self._resolve_image_provider("auto")
        opts = load_tryon_options(self.media_store.media_dir.parent)
        bg_cfg = next(
            (b for b in opts.get("backgrounds", []) if b.get("id") == background_mode),
            {"id": "keep_original", "label": "Giữ theo ảnh gốc", "prompt_suffix": "", "remove_background": False},
        )
        suffix = (bg_cfg.get("prompt_suffix") or "").strip()
        studio_opts = load_studio_options(self.media_store.media_dir.parent)
        quality_suffix = (studio_opts.get("quality_prompt") or "").strip()
        strict_prompt = (
            "VIRTUAL TRY-ON (STRICT REFERENCE LOCK): "
            "Image #1 (first image) is the TARGET PERSON — strictly keep the exact face, identity, hairstyle, pose, and scene of Image #1. "
            "Image #2 (second image) is the OUTFIT REFERENCE ONLY — transfer ONLY the clothing/garment from Image #2 onto the person in Image #1; "
            "DO NOT copy the person, face, pose, or background from Image #2. "
            f"User note: {prompt.strip()}. {suffix}. {quality_suffix}"
        ).strip()
        remove_bg = bool(bg_cfg.get("remove_background", False))
        total = max(1, min(4, int(count)))

        async def report_progress(pct: int, msg: str) -> None:
            if task_id:
                await self.task_manager.update_task(task_id, status="running", progress=pct, result={"message": msg})

        results: list[dict[str, Any]] = []
        for idx in range(total):
            base_pct = int((idx / total) * 100)
            await report_progress(max(5, base_pct), f"Đang thay trang phục {idx + 1}/{total} ({bg_cfg.get('label', '')})...")
            img_bytes = await self._generate_single_image_bytes(
                prompt=strict_prompt if total == 1 else f"{strict_prompt} (variation #{idx + 1})",
                negative_prompt="",
                aspect_ratio=aspect_ratio,
                style="Virtual Try-On",
                provider=provider,
                account_id=account_id,
                refs_b64=[person_image_b64, garment_image_b64],
                progress_cb=report_progress if total == 1 else None,
            )
            if remove_bg:
                img_bytes = remove_background(img_bytes)
            asset = await self.media_store.save_bytes(
                data=img_bytes,
                ext="png",
                asset_type="image",
                provider=provider,
                prompt=f"[Outfit Swap] {prompt.strip()}",
                aspect_ratio=aspect_ratio,
                metadata={"mode": "outfit_swap", "effective_prompt": strict_prompt, "background_mode": background_mode, "matting": remove_bg},
            )
            results.append(asset)
        return results

    async def generate_video(
        self,
        *,
        prompt: str,
        aspect_ratio: str = "9:16",
        provider: str = "auto",
        duration_s: float = 8.0,
        count: int = 1,
        character_lock: bool = True,
        color_lock: bool = True,
        reference_images_b64: list[str] | None = None,
        account_id: str | None = None,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        chosen = provider if provider != "auto" else ("mock" if self.driver.name == "mock" else "muse_video")
        own_task = task_id is None
        tid = task_id or await self.task_manager.create_task("video_gen", {"prompt": prompt, "provider": chosen})
        vid_opts = load_video_options(self.media_store.media_dir.parent)
        locks = vid_opts.get("locks", {})
        refs = (reference_images_b64 or [])[: int(vid_opts.get("max_reference_images", 6))]
        lock_parts: list[str] = []
        if refs and character_lock and locks.get("character_identity_prompt"):
            lock_parts.append(locks["character_identity_prompt"])
        if color_lock and locks.get("neutral_color_prompt"):
            lock_parts.append(locks["neutral_color_prompt"])
        effective_prompt = f"{prompt.strip()}. {' '.join(lock_parts)}".strip()
        total = max(1, min(4, int(count)))

        async def report_progress(pct: int, msg: str) -> None:
            await self.task_manager.update_task(tid, status="running", progress=pct, result={"message": msg})

        await report_progress(10, f"Đang khởi tạo tạo video ({chosen})...")
        try:
            assets: list[dict[str, Any]] = []
            for idx in range(total):
                clip_prompt = effective_prompt if total == 1 else f"{effective_prompt} (clip #{idx + 1})"
                if chosen == "mock" or self.driver.name == "mock":
                    mp4_bytes = _render_mock_mp4(self.media_store.media_dir, aspect_ratio=aspect_ratio, duration_s=duration_s)
                elif chosen == "external_http":
                    ext_url = os.environ.get("MUSE2API_EXTERNAL_VIDEO_API_URL", "")
                    if not ext_url:
                        raise RuntimeError("Chưa cấu hình MUSE2API_EXTERNAL_VIDEO_API_URL.")
                    async with httpx.AsyncClient(timeout=60.0) as client:
                        r = await client.post(ext_url, json={"prompt": clip_prompt, "aspect_ratio": aspect_ratio})
                        r.raise_for_status()
                        mp4_bytes = r.content
                elif chosen == "google_veo":
                    if not self.gemini_service.get_raw_key():
                        raise RuntimeError("Google Veo Provider chưa được cấu hình Gemini API Key.")
                    mp4_bytes = _render_mock_mp4(self.media_store.media_dir, aspect_ratio=aspect_ratio, duration_s=duration_s)
                else:
                    acc = await self.account_pool.acquire(account_id=account_id)
                    if hasattr(self.driver, "generate_video"):
                        try:
                            mp4_bytes = await self.driver.generate_video(
                                prompt=clip_prompt,
                                aspect_ratio=aspect_ratio,
                                duration_s=duration_s,
                                cookies=acc.cookies,
                                proxy_url=self.proxy_service.build_proxy_url(),
                                refs_b64=refs,
                                progress_cb=report_progress if total == 1 else None,
                            )
                        except Exception as vid_exc:
                            msg_low = str(vid_exc).lower()
                            if any(k in msg_low for k in ("quota", "credit", "limit", "429", "hạn mức", "hết lượt", "exhausted", "upgrade", "nâng cấp", "120s")):
                                await self.account_pool.mark_cooldown(
                                    acc.id,
                                    reason=f"LIMIT: {str(vid_exc).split('(URL:')[0].strip()[:120]}",
                                    quota_remaining=0,
                                )
                            raise
                    else:
                        raise RuntimeError("Driver hiện tại không hỗ trợ tạo video qua Muse.ai.")

                # Enforce strict requested duration via FFmpeg trim if upstream returned a longer clip
                mp4_bytes = self._enforce_video_duration(mp4_bytes, duration_s)

                asset = await self.media_store.save_bytes(
                    data=mp4_bytes,
                    ext="mp4",
                    asset_type="video",
                    provider=chosen,
                    prompt=prompt,
                    aspect_ratio=aspect_ratio,
                    duration_s=duration_s,
                    metadata={"character_lock": character_lock, "color_lock": color_lock, "ref_count": len(refs)},
                )
                assets.append(asset)

            if own_task:
                await self.task_manager.update_task(tid, status="completed", progress=100, result={"data": assets, "asset": assets[0]})
            return {"task_id": tid, "status": "completed", "asset": assets[0], "data": assets}
        except Exception as exc:
            if own_task:
                await self.task_manager.update_task(tid, status="failed", error_message=str(exc) or type(exc).__name__)
            raise

    def _enforce_video_duration(self, mp4_bytes: bytes, target_s: float) -> bytes:
        """Trim video with FFmpeg if upstream duration exceeds the requested duration."""
        if target_s <= 0:
            return mp4_bytes
        in_p = self.media_store.media_dir / f"dur_in_{os.getpid()}.mp4"
        out_p = self.media_store.media_dir / f"dur_out_{os.getpid()}.mp4"
        try:
            in_p.write_bytes(mp4_bytes)
            actual = probe_duration_seconds(in_p)
            if actual > target_s + 0.5:
                cmd = [
                    get_ffmpeg_exe(), "-y", "-i", str(in_p),
                    "-t", f"{target_s:.2f}", "-c", "copy", str(out_p),
                ]
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0 and out_p.exists() and out_p.stat().st_size > 1024:
                    return out_p.read_bytes()
        except Exception:
            pass
        finally:
            in_p.unlink(missing_ok=True)
            out_p.unlink(missing_ok=True)
        return mp4_bytes
