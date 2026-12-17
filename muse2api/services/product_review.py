"""Product Review AI Studio (Review Affiliate) service following the original multi-reference flow."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from muse2api.core.media import MediaStore
from muse2api.core.video_merge import merge_videos_with_continuous_narration
from muse2api.db import Database
from muse2api.services.gemini import GeminiService
from muse2api.services.media_gen import MediaGenerationService, _render_mock_mp4
from muse2api.services.proxy import ProxyService
from muse2api.services.vieneu_tts import VieNeuTTSService

DEFAULT_PRODUCT_OPTIONS: dict[str, Any] = {
    "categories": [
        {"id": "home_appliances", "label": "Đồ gia dụng"},
        {"id": "beauty", "label": "Mỹ phẩm & Làm đẹp"},
        {"id": "fashion", "label": "Thời trang & Phụ kiện"},
        {"id": "food_beverage", "label": "Thực phẩm & Đồ uống"},
        {"id": "tech", "label": "Công nghệ & Phụ kiện số"},
    ],
    "interaction_modes": [
        {"id": "hold", "label": "Cầm trên tay giới thiệu"},
        {"id": "use", "label": "Sử dụng trực tiếp"},
        {"id": "unbox", "label": "Mở hộp / Trình diễn chi tiết"},
        {"id": "flatlay", "label": "Đặt trên bàn / Flatlay"},
    ],
    "dialogue_regions": [
        {"id": "nam", "label": "Miền Nam (nha, hen, thiệt, xài...)"},
        {"id": "bac", "label": "Miền Bắc (nhé, nhỉ, ạ, chuẩn chỉnh...)"},
    ],
    "color_presets": [
        {"id": "bright_sales", "label": "Sáng bán hàng (Bright Sales)"},
        {"id": "natural", "label": "Tự nhiên (Neutral)"},
    ],
    "styles": [
        {"id": "tiktok_fast", "name": "Review TikTok Nhịp Nhanh", "tone": "năng động, bắt trend, hook 3 giây đầu"},
        {"id": "storytelling", "name": "Kể Chuyện Trải Nghiệm", "tone": "chân thật, gần gũi, chia sẻ cảm nhận cá nhân"},
        {"id": "expert_unbox", "name": "Chuyên Gia Đánh Giá & Unbox", "tone": "chuyên nghiệp, chi tiết thông số và công dụng"},
        {"id": "problem_solution", "name": "Nêu Vấn Đề → Giải Pháp", "tone": "đánh trúng nỗi đau khách hàng rồi đưa sản phẩm"},
    ],
}


def load_product_options(data_dir: Path) -> dict[str, Any]:
    p = data_dir / "product_options.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(DEFAULT_PRODUCT_OPTIONS, indent=2, ensure_ascii=False), encoding="utf-8")
        return dict(DEFAULT_PRODUCT_OPTIONS)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "categories" in raw:
            return raw
    except Exception:
        pass
    return dict(DEFAULT_PRODUCT_OPTIONS)


def collect_product_ref_images(
    *,
    product_b64: str = "",
    inner_product_b64: str = "",
    model_b64: str = "",
    bg_b64: str = "",
    include_model: bool = True,
) -> tuple[list[str], list[str]]:
    """Collect optional labeled reference images matching the original tool's order."""
    candidates = [
        ("product", "[ẢNH THAM CHIẾU - SẢN PHẨM / BAO BÌ]", product_b64),
        ("inner_product", "[ẢNH THAM CHIẾU - RUỘT BÁNH / BÊN TRONG SẢN PHẨM]", inner_product_b64),
        ("model", "[ẢNH THAM CHIẾU - NHÂN VẬT / NGƯỜI MẪU]", model_b64 if include_model else ""),
        ("bg", "[ẢNH THAM CHIẾU - BỐI CẢNH]", bg_b64),
    ]
    images: list[str] = []
    labels: list[str] = []
    for _, label, b64 in candidates:
        if b64 and b64.strip():
            images.append(b64.strip())
            labels.append(label)
    return images, labels


class ProductReviewService:
    """Orchestrates Product Review analysis, styles, script, dialogue rewrite, imaging, and FFmpeg merge."""

    def __init__(
        self,
        *,
        db: Database,
        data_dir: Path,
        gemini_service: GeminiService,
        proxy_service: ProxyService,
        media_gen: MediaGenerationService,
        media_store: MediaStore,
        vieneu_tts: VieNeuTTSService,
    ) -> None:
        self.db = db
        self.data_dir = data_dir
        self.gemini_service = gemini_service
        self.proxy_service = proxy_service
        self.media_gen = media_gen
        self.media_store = media_store
        self.vieneu_tts = vieneu_tts

    def get_options(self) -> dict[str, Any]:
        return load_product_options(self.data_dir)

    async def _gemini_text(self, prompt: str, refs_b64: list[str] | None = None) -> str:
        key = self.gemini_service.get_raw_key()
        if not key:
            return ""
        parts: list[dict[str, Any]] = [{"text": prompt}]
        for b64 in (refs_b64 or [])[:4]:
            raw = b64.split(",", 1)[-1]
            parts.append({"inlineData": {"mimeType": "image/png", "data": raw}})
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
        try:
            async with httpx.AsyncClient(proxy=self.proxy_service.build_proxy_url(), timeout=30.0) as client:
                resp = await client.post(url, json={"contents": [{"role": "user", "parts": parts}]})
                if resp.status_code == 200:
                    return (
                        resp.json()
                        .get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                        .strip()
                    )
        except Exception:
            pass
        return ""

    async def analyze_image(
        self,
        *,
        image_b64: str,
        category_id: str = "home_appliances",
        prod_name: str = "",
    ) -> dict[str, Any]:
        opts = load_product_options(self.data_dir)
        cat_label = next((c["label"] for c in opts["categories"] if c["id"] == category_id), "Đồ gia dụng")
        ai_summary = await self._gemini_text(
            f"Phân tích ảnh sản phẩm thuộc ngành '{cat_label}'. Trả về mô tả ngắn gọn gồm tên sản phẩm và các thuộc tính nổi bật.",
            refs_b64=[image_b64] if image_b64 else None,
        )
        effective_name = prod_name.strip() or f"Sản phẩm {cat_label}"
        summary = ai_summary or f"{effective_name}: thiết kế tinh tế, màu sắc hài hòa, phù hợp quay review cận cảnh & trải nghiệm thực tế."
        attrs = {"Ngành hàng": cat_label, "Chất lượng": "Sắc nét, dễ nhận diện bao bì"}

        project_id = uuid.uuid4().hex[:10]
        now = datetime.now(timezone.utc).isoformat()
        analysis = {
            "project_id": project_id,
            "category_id": category_id,
            "category_label": cat_label,
            "prod_name": effective_name,
            "prod_attributes": attrs,
            "summary": summary,
        }
        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO product_review_projects (project_id, product_name, product_image_b64, analysis_json, scenes_json, created_at)
                VALUES (?, ?, ?, ?, '[]', ?)
                """,
                (project_id, effective_name, image_b64, json.dumps(analysis, ensure_ascii=False), now),
            )
            await conn.commit()
        return analysis

    async def generate_styles(
        self,
        *,
        category_id: str = "home_appliances",
        category_label: str = "Đồ gia dụng",
        prod_name: str = "",
        interaction_mode: str = "hold",
        custom_bg_desc: str = "",
        product_b64: str = "",
        inner_product_b64: str = "",
        model_b64: str = "",
        bg_b64: str = "",
    ) -> list[dict[str, Any]]:
        opts = load_product_options(self.data_dir)
        refs, labels = collect_product_ref_images(
            product_b64=product_b64,
            inner_product_b64=inner_product_b64,
            model_b64=model_b64,
            bg_b64=bg_b64,
        )
        _ = (category_id, category_label, prod_name, interaction_mode, custom_bg_desc, refs, labels)
        return list(opts.get("styles", DEFAULT_PRODUCT_OPTIONS["styles"]))

    async def generate_script(
        self,
        *,
        project_id: str | None = None,
        category_id: str = "home_appliances",
        category_label: str = "Đồ gia dụng",
        prod_name: str = "Sản phẩm",
        style_id: str = "tiktok_fast",
        dialogue_region: str = "nam",
        include_model: bool = True,
        pov_hands_only: bool = False,
        preserve_packaging_labels: bool = True,
        interaction_mode: str = "hold",
        scene_count: int = 4,
    ) -> dict[str, Any]:
        opts = load_product_options(self.data_dir)
        style_obj = next((s for s in opts["styles"] if s["id"] == style_id), opts["styles"][0])
        is_north = dialogue_region == "bac"
        region_directive = (
            "Giọng Miền Bắc chuẩn mực, tự nhiên (nhé, nhỉ, ạ, thật sự, chuẩn chỉnh)"
            if is_north
            else "Giọng Miền Nam tự nhiên, gần gũi (nha, hen, thiệt, xài, ưng quá trời)"
        )
        preservation_rule = (
            "Giữ nguyên 100% hình dáng, màu sắc và chi tiết sản phẩm; tuyệt đối không bóp méo hay biến dạng sản phẩm."
            + (" Giữ nguyên 100% chữ và nhãn trên bao bì." if preserve_packaging_labels else "")
        )
        camera_mode = "POV chỉ quay đôi tay thao tác với sản phẩm" if pov_hands_only else ("Có người mẫu xuất hiện cùng sản phẩm" if include_model else "Quay cận cảnh sản phẩm")

        ai_text = await self._gemini_text(
            f"Viết kịch bản review affiliate {scene_count} cảnh cho '{prod_name}' ({category_label}). "
            f"Phong cách: {style_obj['name']} ({style_obj['tone']}). Chế độ: {interaction_mode}, {camera_mode}. "
            f"{region_directive}. {preservation_rule} "
            "Trả về JSON array gồm: scene_id, title, visual_prompt, dialogue, duration."
        )

        scenes: list[dict[str, Any]] = []
        if ai_text:
            try:
                s_idx, e_idx = ai_text.find("["), ai_text.rfind("]")
                if s_idx != -1 and e_idx != -1:
                    parsed = json.loads(ai_text[s_idx : e_idx + 1])
                    if isinstance(parsed, list) and parsed:
                        scenes = parsed[:scene_count]
            except Exception:
                scenes = []

        if not scenes:
            hook = f"Mọi người ơi, {prod_name} này xài thiệt sự ưng quá trời luôn nha!" if not is_north else f"Mọi người ơi, {prod_name} này dùng thật sự chuẩn chỉnh luôn nhé!"
            cta = f"Bấm ngay giỏ hàng góc trái để rinh {prod_name} về liền hen!" if not is_north else f"Bấm ngay giỏ hàng góc trái để rinh {prod_name} về nhé!"
            base_scenes = [
                ("Hook 3 giây đầu", f"{camera_mode}, cận cảnh {prod_name} sắc nét, {preservation_rule}", hook, 5),
                ("Trải nghiệm thực tế", f"{camera_mode}, thao tác {interaction_mode} với {prod_name} dưới ánh sáng tự nhiên", f"Cầm {prod_name} trên tay là thấy chắc chắn, chi tiết hoàn thiện rất gọn.", 6),
                ("Điểm nổi bật", f"Macro chi tiết chất liệu và công dụng của {prod_name}, {preservation_rule}", f"Dùng mỗi ngày vừa tiết kiệm thời gian lại cực kỳ tiện lợi.", 6),
                ("Chốt đơn Affiliate", f"{prod_name} đặt trên bàn studio sạch đẹp, ánh sáng nổi bật", cta, 5),
            ]
            for i in range(max(1, min(6, scene_count))):
                t, vp, dlg, dur = base_scenes[i % len(base_scenes)]
                scenes.append({"scene_id": i + 1, "title": t, "visual_prompt": vp, "dialogue": dlg, "duration": dur})

        if project_id:
            async with self.db.connect() as conn:
                await conn.execute(
                    "UPDATE product_review_projects SET selected_style = ?, scenes_json = ? WHERE project_id = ?",
                    (style_obj["id"], json.dumps(scenes, ensure_ascii=False), project_id),
                )
                await conn.commit()

        return {"project_id": project_id, "style": style_obj, "dialogue_region": dialogue_region, "scenes": scenes}

    async def rewrite_dialogue(
        self,
        *,
        prod_name: str = "Sản phẩm",
        current_dialogue: str,
        duration: int = 6,
        dialogue_region: str = "nam",
        mode: str = "fit",
    ) -> str:
        min_w = max(8, duration * 2)
        max_w = max(min_w + 4, duration * 3)
        region_hint = "người Miền Bắc (nhé, nhỉ, ạ, thật sự, chuẩn chỉnh...)" if dialogue_region == "bac" else "người Miền Nam (nha, hen, thiệt, xài, ưng quá trời...)"
        task_desc = (
            f"Căn chỉnh lại độ dài lời thoại hiện tại cho vừa khít {duration} giây (khoảng {min_w}–{max_w} từ)"
            if mode == "fit"
            else f"Viết MỚI HOÀN TOÀN 1 lời thoại khác hẳn lời thoại cũ cho {prod_name} ({min_w}–{max_w} từ cho {duration} giây)"
        )
        ai = await self._gemini_text(f"{task_desc}, giọng {region_hint}:\n{current_dialogue}")
        if ai:
            return ai
        suffix = "nhé!" if dialogue_region == "bac" else "nha!"
        return f"{current_dialogue.strip()} — dùng {prod_name} là ưng ý ngay {suffix}"

    async def generate_scene_image(
        self,
        *,
        image_prompt: str,
        product_b64: str = "",
        inner_product_b64: str = "",
        model_b64: str = "",
        bg_b64: str = "",
        include_model: bool = True,
        pov_hands_only: bool = False,
        preserve_packaging_labels: bool = True,
        aspect_ratio: str = "9:16",
    ) -> dict[str, Any]:
        refs, labels = collect_product_ref_images(
            product_b64=product_b64,
            inner_product_b64=inner_product_b64,
            model_b64=model_b64,
            bg_b64=bg_b64,
            include_model=include_model,
        )
        guidance = " ".join(labels)
        if pov_hands_only:
            guidance += " POV hands-only view."
        if preserve_packaging_labels:
            guidance += " Strictly preserve 100% original product packaging, logo, and text."
        full_prompt = f"{image_prompt.strip()}. {guidance}".strip()
        assets = await self.media_gen.generate_images(
            prompts=[full_prompt],
            aspect_ratio=aspect_ratio,
            style="product",
            reference_images_b64=refs,
        )
        return assets[0]

    async def merge_product_videos(
        self,
        *,
        project_id: str | None = None,
        video_urls: list[str] | None = None,
        scene_video_asset_ids: list[str] | None = None,
        dialogues: list[str] | str = "",
        dub_mode: str = "vieneu",
        voice_id: str = "ngoc_north",
        ratio: str = "9:16",
    ) -> dict[str, Any]:
        narration_text = " ".join(dialogues) if isinstance(dialogues, list) else str(dialogues)
        if not narration_text.strip():
            narration_text = "Sản phẩm chất lượng cao, trải nghiệm thực tế cực kỳ hài lòng."

        audio_asset = None
        audio_path = None
        if dub_mode != "original":
            wav_bytes, dur = self.vieneu_tts.synthesize(narration_text, voice_id=voice_id)
            audio_asset = await self.media_store.save_bytes(
                data=wav_bytes,
                ext="wav",
                asset_type="audio",
                provider="vieneu",
                prompt=narration_text[:120],
                duration_s=dur,
            )
            audio_path = self.media_store.media_dir / audio_asset["file_path"]
        else:
            dur = 4.0

        video_paths: list[Path] = []
        temp_clips: list[Path] = []
        for aid in (scene_video_asset_ids or []):
            asset = await self.media_store.get_asset(aid)
            if asset and asset["asset_type"] == "video":
                video_paths.append(self.media_store.media_dir / asset["file_path"])
        for u in (video_urls or []):
            if "/v1/media/" in u:
                fname = u.split("/v1/media/")[-1]
                p = self.media_store.media_dir / fname
                if p.exists():
                    video_paths.append(p)

        if not video_paths:
            mp4_bytes = _render_mock_mp4(self.media_store.media_dir, aspect_ratio=ratio, duration_s=max(2.0, dur))
            tmp_clip = self.media_store.media_dir / f"tmp_review_{uuid.uuid4().hex[:8]}.mp4"
            tmp_clip.write_bytes(mp4_bytes)
            video_paths.append(tmp_clip)
            temp_clips.append(tmp_clip)

        out_tmp = self.media_store.media_dir / f"merged_review_{uuid.uuid4().hex[:8]}.mp4"
        try:
            res = merge_videos_with_continuous_narration(
                video_paths=video_paths,
                audio_path=audio_path,
                output_path=out_tmp,
                narration_text=narration_text,
            )
            merged_asset = await self.media_store.save_bytes(
                data=out_tmp.read_bytes(),
                ext="mp4",
                asset_type="video",
                provider="ffmpeg-review",
                prompt=f"[Review Affiliate] {narration_text[:80]}",
                aspect_ratio=ratio,
                duration_s=res["duration_s"],
            )
            if project_id:
                async with self.db.connect() as conn:
                    await conn.execute(
                        "UPDATE product_review_projects SET final_video_asset_id = ? WHERE project_id = ?",
                        (merged_asset["asset_id"], project_id),
                    )
                    await conn.commit()
            srt_content = Path(res["srt_path"]).read_text(encoding="utf-8") if res.get("srt_path") else ""
            if res.get("srt_path"):
                Path(res["srt_path"]).unlink(missing_ok=True)
            return {"video": merged_asset, "audio": audio_asset, "srt": srt_content}
        finally:
            out_tmp.unlink(missing_ok=True)
            for tc in temp_clips:
                tc.unlink(missing_ok=True)
