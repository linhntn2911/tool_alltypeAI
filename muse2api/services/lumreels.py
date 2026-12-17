"""LumReels / Video AI Studio service: 77-style catalog, toolchain check, voice preview, and 4-step MP4 pipeline."""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from muse2api.core.media import MediaStore
from muse2api.core.video_merge import (
    get_ffmpeg_exe,
    merge_videos_with_continuous_narration,
    probe_duration_seconds,
)
from muse2api.db import Database
from muse2api.services.gemini import GeminiService
from muse2api.services.lumreels_renderer import (
    build_scene_html,
    find_chrome_executable,
    render_scene_html_to_mp4,
)
from muse2api.services.media_gen import ASPECT_DIMENSIONS, _render_mock_mp4
from muse2api.services.proxy import ProxyService
from muse2api.services.vieneu_tts import VieNeuTTSService


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _find_chrome_executable() -> str | None:
    for candidate in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(candidate)
        if found:
            return found
    win_paths = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in win_paths:
        if path.exists():
            return str(path)
    return None


class LumReelsService:
    """Manages Video AI Studio catalog (77 styles / 9 categories) and async 4-step MP4 jobs."""

    def __init__(
        self,
        *,
        db: Database,
        media_store: MediaStore,
        vieneu_tts: VieNeuTTSService,
        gemini_service: GeminiService,
        proxy_service: ProxyService,
        media_gen: Any = None,
        catalog_path: Path | None = None,
    ) -> None:
        self.db = db
        self.media_store = media_store
        self.vieneu_tts = vieneu_tts
        self.gemini_service = gemini_service
        self.proxy_service = proxy_service
        self.media_gen = media_gen
        self.catalog_path = catalog_path or (
            Path(__file__).resolve().parents[2] / "data" / "video_ai_styles.json"
        )
        self._catalog_cache: dict[str, Any] | None = None
        self._running_tasks: dict[str, asyncio.Task[Any]] = {}

    def _load_catalog(self) -> dict[str, Any]:
        if self._catalog_cache is not None:
            return self._catalog_cache
        if not self.catalog_path.exists():
            raise FileNotFoundError(f"Không tìm thấy file catalog style: {self.catalog_path}")
        raw = json.loads(self.catalog_path.read_text(encoding="utf-8"))
        self._catalog_cache = raw
        return raw

    def get_options(self) -> dict[str, Any]:
        cat = self._load_catalog()
        templates = cat.get("templates", [])
        categories = cat.get("categories", [])
        return {
            "categories": categories,
            "templates": templates,
            "durations": cat.get("durations", []),
            "aspect_ratios": cat.get("aspect_ratios", []),
            "audio_modes": cat.get("audio_modes", []),
            "total_styles": len(templates),
            "total_categories": len(categories),
        }

    def get_template(self, style_id: str) -> dict[str, Any] | None:
        for item in self._load_catalog().get("templates", []):
            if str(item.get("id")) == str(style_id):
                return item
        return None

    def check_toolchain(self) -> dict[str, Any]:
        ffmpeg_ok = False
        ffmpeg_path = ""
        try:
            ffmpeg_path = get_ffmpeg_exe()
            ffmpeg_ok = bool(ffmpeg_path and Path(ffmpeg_path).exists())
        except Exception:
            ffmpeg_ok = False

        chrome_path = _find_chrome_executable()
        chrome_ok = bool(chrome_path)
        cat = self._load_catalog()
        return {
            "ready": ffmpeg_ok,
            "chrome": {"installed": chrome_ok, "path": chrome_path or ""},
            "ffmpeg": {"installed": ffmpeg_ok, "path": ffmpeg_path},
            "catalog_count": len(cat.get("templates", [])),
            "categories_count": len(cat.get("categories", [])),
        }

    def voice_preview(self, voice_id: str, text: str | None = None) -> dict[str, Any]:
        sample_text = (text or "").strip() or (
            "Xin chào, đây là giọng đọc AI từ Video AI Studio. Chúc bạn tạo được những video triệu view!"
        )
        wav_bytes, duration_s = self.vieneu_tts.synthesize(sample_text, voice_id=voice_id)
        return {
            "voice_id": voice_id,
            "backend": self.vieneu_tts.status().get("backend", ""),
            "audio_b64": base64.b64encode(wav_bytes).decode("ascii"),
            "mime_type": "audio/wav",
            "duration_s": round(duration_s, 2),
        }

    async def preview_script(
        self,
        *,
        topic: str,
        host_name: str = "",
        style_id: str = "201",
        duration_s: int = 30,
    ) -> dict[str, Any]:
        cleaned_topic = topic.strip()
        if not cleaned_topic:
            raise ValueError("Vui lòng nhập chủ đề hoặc nội dung video trước khi viết kịch bản.")
        tpl = self.get_template(style_id) or {"id": style_id, "name": "Video AI", "description": ""}
        safe_duration = max(5, min(120, int(duration_s or 30)))
        script = await self._generate_script(
            topic=cleaned_topic,
            host_name=host_name.strip(),
            tpl=tpl,
            duration_s=safe_duration,
        )
        narration = str(script.get("narration") or "").strip()
        word_count = len(narration.split())
        return {
            "title": script.get("title") or cleaned_topic[:80],
            "narration": narration,
            "scenes": script.get("scenes") or [],
            "word_count": word_count,
            "target_duration_s": safe_duration,
            "style_id": str(tpl.get("id", style_id)),
            "style_name": str(tpl.get("name", "")),
            "source": script.get("source", "fallback"),
            "model_used": script.get("model_used"),
            "warning": script.get("warning"),
        }

    async def create_job(
        self,
        *,
        topic: str,
        host_name: str = "",
        category: str = "",
        style_id: str = "201",
        duration_s: int = 30,
        aspect_ratio: str = "9:16",
        voice_id: str = "Thiện Minh",
        audio_mode: str = "voice_bgm_sfx",
        custom_narration: str | None = None,
        custom_scenes: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        cleaned_topic = topic.strip()
        if not cleaned_topic:
            raise ValueError("Vui lòng nhập chủ đề hoặc nội dung video.")

        tpl = self.get_template(style_id)
        if tpl is None:
            templates = self._load_catalog().get("templates", [])
            if not templates:
                raise ValueError("Danh sách style đang trống.")
            tpl = templates[0]
            style_id = str(tpl["id"])

        style_name = str(tpl["name"])
        resolved_category = category.strip() or str(tpl.get("category", ""))
        safe_duration = max(5, min(120, int(duration_s or 30)))
        safe_ratio = aspect_ratio if aspect_ratio in ASPECT_DIMENSIONS else "9:16"
        job_id = f"{datetime.now().strftime('%y%m%d%H%M%S')}-{style_id}-{uuid.uuid4().hex[:4]}"
        now = _now_iso()
        init_logs = [
            f"Khởi tạo job cục bộ [{style_id}, {safe_duration}s, {safe_ratio}, {voice_id}]...",
            f"Đã tạo phiên {job_id}. Bắt đầu luồng Voice-First: viết kịch bản thoại...",
        ]

        init_script_json = None
        if custom_narration and custom_narration.strip():
            init_script_json = json.dumps(
                {
                    "title": cleaned_topic[:80],
                    "narration": custom_narration.strip(),
                    "scenes": custom_scenes or [],
                },
                ensure_ascii=False,
            )

        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO lumreels_jobs (
                    job_id, topic, host_name, category, style_id, style_name,
                    duration_s, aspect_ratio, voice_id, audio_mode,
                    status, step, step_index, progress, logs_json,
                    script_json, output_asset_id, output_url, error_message,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    cleaned_topic,
                    host_name.strip(),
                    resolved_category,
                    style_id,
                    style_name,
                    safe_duration,
                    safe_ratio,
                    voice_id,
                    audio_mode,
                    "running",
                    "SCRIPTING",
                    1,
                    10,
                    json.dumps(init_logs, ensure_ascii=False),
                    init_script_json,
                    None,
                    None,
                    None,
                    now,
                    now,
                ),
            )
            await conn.commit()

        task = asyncio.create_task(self._run_job(job_id))
        self._running_tasks[job_id] = task
        task.add_done_callback(lambda _t: self._running_tasks.pop(job_id, None))
        job = await self.get_job(job_id)
        assert job is not None
        return job

    async def _update_job(
        self,
        job_id: str,
        *,
        status: str | None = None,
        step: str | None = None,
        step_index: int | None = None,
        progress: int | None = None,
        append_log: str | None = None,
        script_json: str | None = None,
        output_asset_id: str | None = None,
        output_url: str | None = None,
        error_message: str | None = None,
    ) -> None:
        async with self.db.connect() as conn:
            cur = await conn.execute(
                "SELECT logs_json FROM lumreels_jobs WHERE job_id = ?", (job_id,)
            )
            row = await cur.fetchone()
            if not row:
                return
            logs = json.loads(row[0] or "[]")
            if append_log:
                logs.append(append_log)

            fields: list[str] = ["logs_json = ?", "updated_at = ?"]
            values: list[Any] = [json.dumps(logs, ensure_ascii=False), _now_iso()]

            for col, val in (
                ("status", status),
                ("step", step),
                ("step_index", step_index),
                ("progress", progress),
                ("script_json", script_json),
                ("output_asset_id", output_asset_id),
                ("output_url", output_url),
                ("error_message", error_message),
            ):
                if val is not None:
                    fields.append(f"{col} = ?")
                    values.append(val)

            values.append(job_id)
            await conn.execute(
                f"UPDATE lumreels_jobs SET {', '.join(fields)} WHERE job_id = ?",
                tuple(values),
            )
            await conn.commit()

    @staticmethod
    def _category_character_prompt(
        category: str, style_name: str, style_desc: str, topic: str, host_name: str
    ) -> str:
        cat_lower = category.lower()
        host_part = f"hosting as '{host_name}', " if host_name else ""
        motion_suffix = "actively speaking and gesturing with hands, expressive facial animation, dynamic body movement, smooth cinematic camera motion"
        if "người que" in cat_lower or "vẽ tay" in cat_lower or "chibi" in style_name.lower():
            return (
                f"Animated stick-figure / chibi narrator character {host_part}explaining '{topic}', "
                f"{motion_suffix}, hand-drawn whiteboard diagrams appearing dynamically, style: {style_name} ({style_desc})"
            )
        if "tin tức" in cat_lower or "công nghệ" in cat_lower:
            return (
                f"Charismatic AI tech news anchor character {host_part}presenting '{topic}' "
                f"in a sleek modern broadcast studio, {motion_suffix}, floating animated HUD data cards, style: {style_name} ({style_desc})"
            )
        if "kể chuyện" in cat_lower or "bí ẩn" in cat_lower:
            return (
                f"Atmospheric cinematic storyteller / detective character {host_part}in dramatic moody lighting "
                f"narrating '{topic}', {motion_suffix}, rich animated storytelling scene, style: {style_name} ({style_desc})"
            )
        if "quảng cáo" in cat_lower or "bán hàng" in cat_lower:
            return (
                f"Confident presenter character {host_part}actively demonstrating key benefits of '{topic}' "
                f"in bright studio spotlight, {motion_suffix}, crisp animated product callouts, style: {style_name} ({style_desc})"
            )
        if "văn hóa" in cat_lower:
            return (
                f"Vietnamese cultural storyteller character {host_part}in heritage-inspired setting "
                f"narrating '{topic}', {motion_suffix}, warm cinematic lighting, style: {style_name} ({style_desc})"
            )
        return (
            f"Relatable speaking host character {host_part}facing camera, {motion_suffix}, "
            f"with dynamic motion-graphic elements illustrating '{topic}', style: {style_name} ({style_desc})"
        )

    @staticmethod
    def _category_writing_guide(category: str, style_name: str, style_desc: str) -> str:
        cat_lower = category.lower()
        if "tài chính" in cat_lower or "giáo dục" in cat_lower:
            return (
                "Thể loại Giáo dục & Tài chính: Mở đầu bằng 1 câu HOOK đánh trúng nỗi đau/sai lầm phổ biến trong 3 giây đầu. "
                "Dùng con số hoặc ví dụ thực tế cụ thể (không nói lý thuyết chung chung). Chia 2-3 ý ngắn gọn, dễ nhớ, áp dụng được ngay."
            )
        if "tin tức" in cat_lower or "công nghệ" in cat_lower:
            return (
                "Thể loại Tin tức & Công nghệ: Giọng biên tập viên sắc bén, câu ngắn nhịp nhanh. "
                "Mở đầu bằng sự kiện/con số gây chú ý ngay lập tức, giải thích vì sao người xem bị ảnh hưởng và kết luận dứt khoát."
            )
        if "kể chuyện" in cat_lower or "bí ẩn" in cat_lower:
            return (
                "Thể loại Kể chuyện & Bí ẩn: Giọng kể lôi cuốn, giàu không khí. "
                "Mở đầu bằng 1 chi tiết kỳ lạ hoặc câu hỏi khiến người xem không thể lướt qua, dẫn dắt tăng dần kịch tính và chốt bằng cú twist hoặc thông điệp đắt giá."
            )
        if "quảng cáo" in cat_lower or "bán hàng" in cat_lower:
            return (
                "Thể loại Quảng cáo & Bán hàng: Áp dụng Hook 3s -> Nỗi đau người dùng -> Giải pháp/Lợi ích cụ thể -> Kêu gọi hành động tự nhiên, thuyết phục như trải nghiệm thật."
            )
        if "người que" in cat_lower or "vẽ tay" in cat_lower:
            return (
                "Thể loại Người que & Giải thích: Giọng dí dỏm, đời thường, ví von hình ảnh sinh động như đang trò chuyện trực tiếp với bạn thân."
            )
        if "văn hóa" in cat_lower:
            return (
                "Thể loại Văn hóa Việt Nam: Giọng kể truyền cảm, giàu hình ảnh lịch sử-văn hóa, tự hào nhưng gần gũi, ngôn từ mộc mạc mà sâu sắc."
            )
        if "đời sống" in cat_lower or "giải trí" in cat_lower:
            return (
                "Thể loại Đời sống & Giải trí: Nhịp nhanh, trẻ trung, bắt insight đời thường khiến người xem thấy 'đúng quá'."
            )
        return (
            f"Phong cách '{style_name}' ({style_desc}): Mở đầu bằng câu Hook cực mạnh trong 3 giây đầu, "
            "nội dung đi thẳng vào giá trị cốt lõi với ví dụ cụ thể, câu văn nói tự nhiên (không văn viết sách giáo khoa), kết bằng lời kêu gọi ngắn gọn."
        )

    async def _generate_script(
        self,
        *,
        topic: str,
        host_name: str,
        tpl: dict[str, Any],
        duration_s: int,
    ) -> dict[str, Any]:
        style_name = str(tpl.get("name", "Default"))
        style_desc = str(tpl.get("description", ""))
        category = str(tpl.get("category", ""))
        target_words = max(60, int(duration_s * 3.4))
        guide = self._category_writing_guide(category, style_name, style_desc)
        char_rule = self._category_character_prompt(category, style_name, style_desc, topic, host_name)
        key = self.gemini_service.get_raw_key()
        gemini_err: str | None = None
        if key:
            prompt = (
                f"Bạn là biên kịch & đạo diễn hình ảnh video ngắn triệu view (TikTok/Reels/Shorts). "
                f"Hãy viết kịch bản lời thoại ĐÚNG {duration_s} giây: BẮT BUỘC viết đủ từ {int(target_words * 0.92)} đến {int(target_words * 1.1)} từ tiếng Việt tự nhiên (tốc độ đọc ~3.3 từ/giây để đọc kín trọn vẹn {duration_s} giây, KHÔNG viết ngắn hơn).\n"
                f"- Chủ đề: {topic}\n"
                f"- Danh mục: {category or 'Tổng hợp'}\n"
                f"- Style hình ảnh: {style_name} ({style_desc})\n"
                f"{f'- Thương hiệu kênh (Host): {host_name}' if host_name else ''}\n"
                f"- Yêu cầu thể loại: {guide}\n"
                f"- Quy định tạo nhân vật & bối cảnh: {char_rule}\n"
                "- Quy tắc BẮT BUỘC: Viết văn nói tự nhiên, câu ngắn gọn, có nhịp ngắt nghỉ rõ ràng; KHÔNG nhắc tên style hình ảnh vào lời thoại; KHÔNG dùng các câu mở đầu sáo rỗng kiểu 'Bạn đã bao giờ tự hỏi...', 'Hôm nay chúng ta cùng khám phá...', 'Với phong cách...'; KHÔNG dùng gạch đầu dòng trong narration.\n"
                "Trả về DUY NHẤT JSON hợp lệ gồm:\n"
                '{"title": str, "narration": str, "scenes": [{"index": int, "visual": str, "caption": str, "media_prompt": str}]} '
                "(từ 4 đến 6 phân cảnh khớp nội dung; mỗi phân cảnh phải có media_prompt tiếng Anh chi tiết mô tả nhân vật nói/minh họa theo đúng phong cách và chủ đề)."
            )
            cfg_model = str(self.gemini_service.get_public_config().get("default_model") or "gemini-3-flash-preview")
            candidate_models: list[str] = []
            for m in (cfg_model, "gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash"):
                if m and m not in candidate_models:
                    candidate_models.append(m)
            async with httpx.AsyncClient(
                proxy=self.proxy_service.build_proxy_url(), timeout=20.0
            ) as client:
                for model_name in candidate_models:
                    try:
                        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
                        resp = await client.post(
                            url,
                            json={
                                "contents": [{"parts": [{"text": prompt}]}],
                                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.85},
                            },
                        )
                        if resp.status_code == 200:
                            data = resp.json()
                            text = (
                                data.get("candidates", [{}])[0]
                                .get("content", {})
                                .get("parts", [{}])[0]
                                .get("text", "")
                            ).strip()
                            if text.startswith("```"):
                                text = text.strip("`").removeprefix("json").strip()
                            parsed = json.loads(text)
                            if isinstance(parsed, dict) and parsed.get("narration"):
                                parsed["source"] = "gemini"
                                parsed["model_used"] = model_name
                                return parsed
                        else:
                            gemini_err = f"Gemini ({model_name}) trả về HTTP {resp.status_code}"
                    except Exception as exc:
                        gemini_err = f"Lỗi gọi Gemini ({model_name}): {exc}"
        else:
            gemini_err = "Chưa cấu hình Gemini API Key trong Cài đặt nên đang dùng kịch bản mẫu cục bộ."

        # Category-aware fallback (when Gemini key is missing or unreachable)
        host_tag = f"Cùng {host_name} " if host_name else ""
        cat_lower = category.lower()
        if "bí ẩn" in cat_lower or "kể chuyện" in cat_lower:
            parts = [
                f"Ít ai ngờ rằng đằng sau câu chuyện {topic} lại ẩn chứa một sự thật khiến nhiều người giật mình.",
                "Mọi chuyện bắt đầu từ những dấu hiệu tưởng chừng rất bình thường, nhưng càng lật lại từng mốc thời gian, bức màn bí ẩn mới dần hé lộ.",
                "Chi tiết then chốt nằm ở bước ngoặt thứ hai, nơi mọi mảnh ghép tưởng rời rạc lại khớp nhau đến kỳ lạ.",
            ]
        elif "bán hàng" in cat_lower or "quảng cáo" in cat_lower:
            parts = [
                f"Nếu bạn vẫn đang đau đầu vì {topic}, đừng vội lướt qua video này!",
                f"{host_tag}chỉ mất đúng {duration_s} giây để cho bạn thấy cách xử lý gọn nhẹ mà hiệu quả gấp đôi.",
                "Điểm ăn tiền nhất là tính thực tế: dễ dùng ngay, tiết kiệm thời gian và tránh lãng phí không đáng có.",
            ]
        elif "tin tức" in cat_lower or "công nghệ" in cat_lower:
            parts = [
                f"Tin nóng đáng chú ý: {topic} đang tạo ra làn sóng bàn luận cực lớn ngay lúc này.",
                "Thay đổi này tác động trực tiếp đến cách chúng ta làm việc, tối ưu thời gian và tiếp cận thông tin mỗi ngày.",
                "Ba điểm cốt lõi bạn cần cập nhật ngay: tốc độ xử lý, chi phí tối ưu và xu hướng dịch chuyển sắp tới.",
            ]
        else:
            parts = [
                f"Nếu bạn muốn cải thiện {topic} mà vẫn loay hoay chưa biết bắt đầu từ đâu, hãy thử ngay 3 bước đơn giản này.",
                f"Thứ nhất, xác định rõ việc quan trọng nhất cần làm trước thay vì ôm đồm quá nhiều thứ cùng lúc.",
                "Thứ hai, gom các đầu việc giống nhau xử lý trong một khung giờ cố định để tránh bị phân tâm liên tục.",
                "Cuối cùng, loại bỏ những bước thừa lặp đi lặp lại mỗi ngày để giữ nhịp làm việc gọn và hiệu quả hơn.",
            ]

        if duration_s >= 45:
            parts.append("Chỉ cần giữ đúng kỷ luật này trong 30 ngày đầu tiên, bạn sẽ thấy áp lực cuối tháng giảm đi rõ rệt.")
        if duration_s >= 60:
            parts.append("Rất nhiều người từng bế tắc vì không có khung đo lường cụ thể đã xoay chuyển hoàn toàn cục diện nhờ thay đổi nhỏ này.")
        if duration_s >= 90:
            parts.append("Hãy thử kiểm tra lại thói quen của chính mình ngay tối nay và ghi chú lại điều bạn muốn cải thiện đầu tiên.")
        parts.append(f"Lưu lại video này và theo dõi {host_name or 'kênh'} để xem thêm nhiều nội dung thực chiến mỗi ngày!")

        narration = " ".join(parts)
        return {
            "title": topic[:80],
            "narration": narration,
            "scenes": [
                {
                    "index": 1,
                    "visual": f"Hook 3s đầu: Nhân vật dẫn chuyện xuất hiện ({style_name})",
                    "caption": topic[:55],
                    "media_prompt": f"{char_rule}, opening hook shot, dramatic framing",
                },
                {
                    "index": 2,
                    "visual": "Nhân vật phân tích vấn đề & minh họa trực quan",
                    "caption": style_desc[:60] or topic[:60],
                    "media_prompt": f"{char_rule}, explaining core problem with visual infographic cards",
                },
                {
                    "index": 3,
                    "visual": "Minh họa giải pháp & ví dụ áp dụng thực tế",
                    "caption": f"Chuẩn nhịp {duration_s}s",
                    "media_prompt": f"{char_rule}, demonstrating practical solution step by step",
                },
                {
                    "index": 4,
                    "visual": "Nhân vật chốt thông điệp & CTA theo dõi kênh",
                    "caption": host_name or "TK Studio",
                    "media_prompt": f"{char_rule}, confident closing call-to-action pose",
                },
            ],
            "source": "fallback",
            "warning": gemini_err,
        }

    async def _run_job(self, job_id: str) -> None:
        job = await self.get_job(job_id)
        if not job:
            return
        try:
            tpl = self.get_template(job["style_id"]) or {
                "id": job["style_id"],
                "name": job["style_name"],
                "description": "",
            }
            # Step 1: Scripting (reuse user-approved script if provided)
            existing_script = job.get("script")
            if isinstance(existing_script, dict) and str(existing_script.get("narration") or "").strip():
                script = existing_script
                await self._update_job(
                    job_id,
                    step="SCRIPTING",
                    step_index=1,
                    progress=35,
                    append_log="Bước 1/4: Sử dụng kịch bản lời thoại bạn đã duyệt & chỉnh sửa.",
                )
            else:
                await self._update_job(
                    job_id,
                    step="SCRIPTING",
                    step_index=1,
                    progress=22,
                    append_log="Bước 1/4: Đang viết kịch bản lời thoại chuyên nghiệp...",
                )
                script = await self._generate_script(
                    topic=job["topic"],
                    host_name=job.get("host_name") or "",
                    tpl=tpl,
                    duration_s=int(job["duration_s"]),
                )
                await self._update_job(
                    job_id,
                    progress=35,
                    script_json=json.dumps(script, ensure_ascii=False),
                    append_log=f"Hoàn tất kịch bản ({len(script.get('scenes', []))} phân cảnh).",
                )
            narration = str(script.get("narration") or job["topic"])

            # Step 2: TTS
            await self._update_job(
                job_id,
                step="TTS",
                step_index=2,
                progress=50,
                append_log=f"Bước 2/4: Đang tổng hợp giọng đọc AI ({job['voice_id']})...",
            )
            wav_bytes, tts_duration = await asyncio.to_thread(
                self.vieneu_tts.synthesize, narration, job["voice_id"]
            )
            await self._update_job(
                job_id,
                progress=65,
                append_log=f"Đã tạo audio giọng đọc ({tts_duration:.1f}s, chế độ {job['audio_mode']}).",
            )

            # Step 3 & 4: Voice-First HTML5 Canvas (<scene_html>) + Headless Chrome + FFmpeg Mux
            await self._update_job(
                job_id,
                step="RENDER",
                step_index=3,
                progress=72,
                append_log=f"Bước 3/4: Đang dựng cảnh HTML5 Canvas động ({job['style_name']}, {job['aspect_ratio']}) khớp timeline giọng đọc...",
            )

            scenes = script.get("scenes") or [
                {"index": 1, "visual": job["topic"], "caption": job["topic"][:55]}
            ]
            active_scenes = scenes[:6]
            target_dur = float(job["duration_s"])

            words = narration.split()
            n_sc = max(1, len(active_scenes))
            chunk_sz = max(1, (len(words) + n_sc - 1) // n_sc)
            timeline: list[dict[str, Any]] = []
            seg_dur = target_dur / n_sc
            for idx, sc in enumerate(active_scenes):
                beat_words = words[idx * chunk_sz : (idx + 1) * chunk_sz]
                beat_text = " ".join(beat_words).strip() or str(sc.get("caption") or job["topic"])
                timeline.append(
                    {
                        "index": idx + 1,
                        "scene_from": round(idx * seg_dur, 2),
                        "scene_to": round((idx + 1) * seg_dur, 2),
                        "caption": str(sc.get("caption") or beat_text[:60]),
                        "visual": str(sc.get("visual") or ""),
                        "text": beat_text,
                    }
                )

            w, h = ASPECT_DIMENSIONS.get(job["aspect_ratio"], (360, 640))
            if job["aspect_ratio"] == "9:16":
                w, h = 540, 960
            elif job["aspect_ratio"] == "16:9":
                w, h = 960, 540
            elif job["aspect_ratio"] == "1:1":
                w, h = 640, 640
            w = w if w % 2 == 0 else w + 1
            h = h if h % 2 == 0 else h + 1

            scene_html = build_scene_html(
                width=w,
                height=h,
                duration_s=target_dur,
                style_id=str(job["style_id"]),
                style_name=str(job["style_name"]),
                category=str(job.get("category") or tpl.get("category") or ""),
                host_name=str(job.get("host_name") or ""),
                topic=str(job["topic"]),
                timeline=timeline,
            )

            chrome_rendered_bytes: bytes | None = None
            if not os.environ.get("PYTEST_CURRENT_TEST") and find_chrome_executable():
                await self._update_job(
                    job_id,
                    progress=78,
                    append_log="Đang render từng khung hình HTML5 (nhân vật nhép miệng & đồ họa chuyển động) qua Headless Chrome...",
                )
                with tempfile.TemporaryDirectory() as tmp_chrome:
                    chrome_mp4 = Path(tmp_chrome) / "chrome_scene.mp4"
                    ok = await render_scene_html_to_mp4(
                        scene_html=scene_html,
                        width=w,
                        height=h,
                        duration_s=target_dur,
                        output_mp4=chrome_mp4,
                        fps=20,
                    )
                    if ok and chrome_mp4.exists():
                        chrome_rendered_bytes = chrome_mp4.read_bytes()
                        await self._update_job(
                            job_id,
                            progress=86,
                            append_log="✅ Render Headless Chrome hoàn tất! Đang ghép giọng đọc & phụ đề...",
                        )

            def _render_and_mux() -> tuple[bytes, float]:
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_dir = Path(tmp)
                    ffmpeg = get_ffmpeg_exe()
                    clip_path = tmp_dir / "base_clip.mp4"
                    if chrome_rendered_bytes:
                        clip_path.write_bytes(chrome_rendered_bytes)
                    else:
                        raw_mp4 = _render_mock_mp4(
                            tmp_dir,
                            aspect_ratio=job["aspect_ratio"],
                            duration_s=target_dur,
                        )
                        clip_path.write_bytes(raw_mp4)

                    raw_audio_path = tmp_dir / "raw_narration.wav"
                    raw_audio_path.write_bytes(wav_bytes)
                    audio_path = tmp_dir / "narration.wav"
                    pad_proc = subprocess.run(
                        [
                            ffmpeg, "-y", "-i", str(raw_audio_path),
                            "-af", "apad", "-t", f"{target_dur:.2f}",
                            str(audio_path),
                        ],
                        capture_output=True,
                        text=True,
                    )
                    if pad_proc.returncode != 0 or not audio_path.exists():
                        audio_path = raw_audio_path

                    final_path = tmp_dir / "final_lumreels.mp4"
                    merge_videos_with_continuous_narration(
                        video_paths=[clip_path],
                        audio_path=audio_path,
                        output_path=final_path,
                        narration_text=narration,
                    )
                    final_bytes = final_path.read_bytes()
                    dur = probe_duration_seconds(final_path) or target_dur
                    return final_bytes, dur

            await self._update_job(
                job_id,
                step="MUX",
                step_index=4,
                progress=92,
                append_log="Bước 4/4: Đang ghép MP4, phụ đề SRT và âm thanh hoàn chỉnh...",
            )
            mp4_bytes, final_dur = await asyncio.to_thread(_render_and_mux)

            saved = await self.media_store.save_bytes(
                data=mp4_bytes,
                ext="mp4",
                asset_type="video",
                provider="lumreels-studio",
                prompt=f"[{job['style_id']} - {job['style_name']}] {job['topic']}",
                aspect_ratio=job["aspect_ratio"],
                duration_s=round(final_dur, 2),
                metadata={
                    "job_id": job_id,
                    "style_id": job["style_id"],
                    "style_name": job["style_name"],
                    "voice_id": job["voice_id"],
                    "audio_mode": job["audio_mode"],
                    "host_name": job.get("host_name") or "",
                },
            )
            output_url = f"/v1/media/{saved['file_path']}"
            await self._update_job(
                job_id,
                status="completed",
                step="DONE",
                step_index=4,
                progress=100,
                output_asset_id=saved["asset_id"],
                output_url=output_url,
                append_log=f"Hoàn tất! Video MP4 đã sẵn sàng ({final_dur:.1f}s).",
            )
        except Exception as exc:
            await self._update_job(
                job_id,
                status="failed",
                step="ERROR",
                error_message=str(exc),
                append_log=f"Lỗi xử lý: {exc}",
            )

    def _row_to_dict(self, row: Any) -> dict[str, Any]:
        return {
            "job_id": row[0],
            "topic": row[1],
            "host_name": row[2] or "",
            "category": row[3] or "",
            "style_id": row[4],
            "style_name": row[5],
            "duration_s": row[6],
            "aspect_ratio": row[7],
            "voice_id": row[8],
            "audio_mode": row[9],
            "status": row[10],
            "step": row[11],
            "step_index": row[12],
            "progress": row[13],
            "logs": json.loads(row[14] or "[]"),
            "script": json.loads(row[15]) if row[15] else None,
            "output_asset_id": row[16],
            "output_url": row[17],
            "error_message": row[18],
            "created_at": row[19],
            "updated_at": row[20],
        }

    async def list_jobs(self, limit: int = 50) -> list[dict[str, Any]]:
        async with self.db.connect() as conn:
            cur = await conn.execute(
                """
                SELECT job_id, topic, host_name, category, style_id, style_name,
                       duration_s, aspect_ratio, voice_id, audio_mode,
                       status, step, step_index, progress, logs_json,
                       script_json, output_asset_id, output_url, error_message,
                       created_at, updated_at
                FROM lumreels_jobs ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            )
            rows = await cur.fetchall()
            return [self._row_to_dict(r) for r in rows]

    async def get_job(self, job_id: str) -> dict[str, Any] | None:
        async with self.db.connect() as conn:
            cur = await conn.execute(
                """
                SELECT job_id, topic, host_name, category, style_id, style_name,
                       duration_s, aspect_ratio, voice_id, audio_mode,
                       status, step, step_index, progress, logs_json,
                       script_json, output_asset_id, output_url, error_message,
                       created_at, updated_at
                FROM lumreels_jobs WHERE job_id = ?
                """,
                (job_id,),
            )
            row = await cur.fetchone()
            return self._row_to_dict(row) if row else None

    async def delete_job(self, job_id: str) -> bool:
        task = self._running_tasks.get(job_id)
        if task and not task.done():
            task.cancel()
        async with self.db.connect() as conn:
            cur = await conn.execute(
                "DELETE FROM lumreels_jobs WHERE job_id = ?",
                (job_id,),
            )
            await conn.commit()
            return cur.rowcount > 0

    async def clear_jobs(self) -> int:
        for task in list(self._running_tasks.values()):
            if not task.done():
                task.cancel()
        async with self.db.connect() as conn:
            cur = await conn.execute("DELETE FROM lumreels_jobs")
            await conn.commit()
            return cur.rowcount
