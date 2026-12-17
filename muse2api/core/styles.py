"""Configurable Art Styles catalog with prompt modifiers for image generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_ART_STYLES: list[dict[str, str]] = [
    {"id": "default", "name": "Mặc định", "subtitle": "Tự nhiên", "color": "#F97316", "prompt_suffix": ""},
    {"id": "realistic", "name": "Chân thực", "subtitle": "Ảnh 8K", "color": "#EAB308", "prompt_suffix": "photorealistic, 8K UHD, natural lighting, sharp focus, ultra detailed"},
    {"id": "cinematic", "name": "Điện ảnh", "subtitle": "Màu phim", "color": "#0EA5E9", "prompt_suffix": "cinematic film still, anamorphic lens, dramatic color grading, shallow depth of field"},
    {"id": "anime", "name": "Anime", "subtitle": "Ghibli", "color": "#EC4899", "prompt_suffix": "Studio Ghibli anime style, hand-painted background, soft cel shading, vibrant colors"},
    {"id": "cyberpunk", "name": "Cyberpunk", "subtitle": "Đèn Neon", "color": "#06B6D4", "prompt_suffix": "cyberpunk aesthetic, glowing neon lights, futuristic night atmosphere, high contrast"},
    {"id": "3d_render", "name": "3D Render", "subtitle": "Pixar 3D", "color": "#8B5CF6", "prompt_suffix": "Pixar 3D animation style, Octane render, soft global illumination, expressive proportions"},
    {"id": "watercolor", "name": "Màu nước", "subtitle": "Loang màu", "color": "#3B82F6", "prompt_suffix": "watercolor painting, soft pigment bleeding, textured cold-press paper, artistic brushstrokes"},
    {"id": "oil_painting", "name": "Sơn dầu", "subtitle": "Cọ cổ điển", "color": "#F97316", "prompt_suffix": "classic oil painting on canvas, visible impasto brushwork, rich warm tones"},
    {"id": "vector", "name": "Vector", "subtitle": "Hình phẳng", "color": "#D946EF", "prompt_suffix": "flat vector illustration, clean geometric shapes, crisp edges, modern graphic design"},
    {"id": "product", "name": "Sản phẩm", "subtitle": "Studio TM", "color": "#10B981", "prompt_suffix": "commercial product photography, clean studio softbox lighting, crisp reflections, e-commerce aesthetic"},
    {"id": "fantasy", "name": "Fantasy", "subtitle": "Sử thi", "color": "#A855F7", "prompt_suffix": "epic fantasy concept art, ethereal atmosphere, intricate magical details, dramatic lighting"},
    {"id": "isometric", "name": "Isometric", "subtitle": "Góc 3D", "color": "#F59E0B", "prompt_suffix": "isometric 3D diorama view, clean miniature architecture, soft studio lighting"},
    {"id": "pixel_art", "name": "Pixel Art", "subtitle": "Cổ điển", "color": "#EF4444", "prompt_suffix": "retro 16-bit pixel art, crisp pixel grid, nostalgic game sprite palette"},
    {"id": "portrait", "name": "Chân dung", "subtitle": "Xóa phông", "color": "#FB923C", "prompt_suffix": "professional portrait photography, 85mm f/1.4 lens, creamy bokeh background, natural skin texture"},
    {"id": "vintage_film", "name": "Phim cổ", "subtitle": "Hoài niệm", "color": "#CA8A04", "prompt_suffix": "vintage 35mm analog film, subtle film grain, warm nostalgic tones, Kodak Portra aesthetic"},
]


def load_art_styles(data_dir: Path) -> list[dict[str, str]]:
    """Load art styles from data/art_styles.json if present, seeding defaults on first access."""
    styles_path = data_dir / "art_styles.json"
    if not styles_path.exists():
        styles_path.parent.mkdir(parents=True, exist_ok=True)
        styles_path.write_text(json.dumps(DEFAULT_ART_STYLES, indent=2, ensure_ascii=False), encoding="utf-8")
        return list(DEFAULT_ART_STYLES)
    try:
        raw = json.loads(styles_path.read_text(encoding="utf-8"))
        if isinstance(raw, list) and raw:
            return raw
    except Exception:
        pass
    return list(DEFAULT_ART_STYLES)


def apply_style_to_prompt(prompt: str, style_id_or_name: str, styles: list[dict[str, str]]) -> tuple[str, dict[str, str]]:
    """Find matching style and append its prompt_suffix to the user prompt."""
    key = (style_id_or_name or "default").strip().lower()
    matched = next(
        (s for s in styles if s.get("id", "").lower() == key or s.get("name", "").lower() == key),
        styles[0] if styles else {"id": "default", "name": "Mặc định", "subtitle": "Tự nhiên", "prompt_suffix": ""},
    )
    suffix = (matched.get("prompt_suffix") or "").strip()
    if suffix and suffix.lower() not in prompt.lower():
        return f"{prompt.strip()}, {suffix}", matched
    return prompt.strip(), matched


DEFAULT_PROMPT_TEMPLATES: list[dict[str, Any]] = [
    {
        "category": "CHÂN DUNG",
        "items": [
            "Chân dung thiếu nữ mặc cổ phục Việt bên hiên gỗ cổ, ánh nắng chiều dịu nhẹ, bokeh mượt",
            "Chân dung chàng trai trẻ đọc sách trong quán trà chiều, ánh sáng cửa sổ bên hông, tông màu ấm",
            "Chân dung nghệ nhân gốm Bát Tràng đang chuốt đất sét, ánh sáng studio tương phản nhẹ, chi tiết sắc nét",
        ],
    },
    {
        "category": "PHONG CẢNH",
        "items": [
            "Đồi chè Mộc Châu buổi sáng sớm phủ sương mỏng, tia nắng vàng xuyên qua thung lũng",
            "Thác Bản Giốc hùng vĩ mùa nước xanh ngọc, cầu vồng nhẹ trên mặt nước, góc nhìn flycam",
            "Bờ biển Phú Quốc lúc hoàng hôn tím hồng, hàng dừa nghiêng bóng trên cát mịn",
        ],
    },
    {
        "category": "SẢN PHẨM",
        "items": [
            "Lọ serum dưỡng da thủy tinh xanh đặt trên phiến đá travertine, ánh nắng xiên và bóng lá nhiệt đới",
            "Tai nghe không dây màu kem đặt trên bàn gỗ tối giản, ánh sáng studio mềm, nền trung tính sang trọng",
            "Hộp trà sen thủ công bọc giấy mỹ thuật, đặt cạnh tách trà nóng bốc khói nhẹ, góc chụp cận cảnh",
        ],
    },
    {
        "category": "KIẾN TRÚC",
        "items": [
            "Ngôi nhà gỗ phong cách Japandi giữa vườn sỏi trắng và hồ cá koi, ánh sáng ban mai",
            "Thư viện hiện đại mái vòm kính cong, ánh nắng rọi qua giếng trời xuống cầu thang xoắn ốc",
            "Con hẻm nhỏ Sài Gòn sau cơn mưa đêm, biển hiệu neon phản chiếu trên mặt đường ướt",
        ],
    },
    {
        "category": "FANTASY / SCI-FI",
        "items": [
            "Khu rừng phát sáng với những cây nấm khổng lồ màu lam ngọc, đom đóm bay lượn trong đêm huyền bí",
            "Trạm không gian quỹ đạo quay quanh hành tinh xanh ngọc, tàu con thoi đang cập bến, ánh sáng chân thực",
            "Pháp sư trẻ cầm trượng pha lê đứng trên vách đá nhìn xuống thung lũng mây trôi",
        ],
    },
    {
        "category": "ẨM THỰC",
        "items": [
            "Tô bún chả Hà Nội đầy đặn với thịt nướng xém cạnh, chén nước mắm ớt tỏi và rau sống tươi xanh",
            "Ly trà sữa matcha kem cheese phân tầng rõ nét trên bàn đá trắng, giọt sương lạnh bám quanh thành ly",
            "Đĩa bánh cuốn nóng rắc hành phi giòn vàng và chả lụa, ánh sáng tự nhiên từ cửa sổ quán sáng",
        ],
    },
    {
        "category": "LOGO & ICON",
        "items": [
            "Logo tối giản hình chim lạc cách điệu kết hợp nét tròn hiện đại, hai tông màu xanh navy và vàng đồng",
            "Bộ 6 icon 3D mềm mại cho ứng dụng tài chính cá nhân, bo góc tròn, nền trắng sạch sẽ",
            "Linh vật chú cáo nhỏ đeo tai nghe chơi game, phong cách sticker vector viền trắng rõ nét",
        ],
    },
]


def load_prompt_templates(data_dir: Path) -> list[dict[str, Any]]:
    """Load prompt templates from data/prompt_templates.json, seeding defaults on first access."""
    tpl_path = data_dir / "prompt_templates.json"
    if not tpl_path.exists():
        tpl_path.parent.mkdir(parents=True, exist_ok=True)
        tpl_path.write_text(json.dumps(DEFAULT_PROMPT_TEMPLATES, indent=2, ensure_ascii=False), encoding="utf-8")
        return list(DEFAULT_PROMPT_TEMPLATES)
    try:
        raw = json.loads(tpl_path.read_text(encoding="utf-8"))
        if isinstance(raw, list) and raw:
            return raw
    except Exception:
        pass
    return list(DEFAULT_PROMPT_TEMPLATES)


DEFAULT_TRYON_OPTIONS: dict[str, Any] = {
    "counts": [
        {"value": 1, "label": "1 ảnh"},
        {"value": 2, "label": "2 biến thể"},
        {"value": 3, "label": "3 biến thể"},
        {"value": 4, "label": "4 biến thể"},
    ],
    "backgrounds": [
        {
            "id": "keep_original",
            "label": "Giữ theo ảnh gốc",
            "prompt_suffix": "giữ nguyên bối cảnh và phông nền gốc của ảnh người mẫu",
            "remove_background": False,
        },
        {
            "id": "studio_solid",
            "label": "Nền đặc Studio",
            "prompt_suffix": "phông nền studio trơn tối giản, ánh sáng studio đều và sắc nét",
            "remove_background": False,
        },
        {
            "id": "transparent_png",
            "label": "Tách nền (PNG)",
            "prompt_suffix": "nền trắng đồng nhất dễ tách phông",
            "remove_background": True,
        },
    ],
}


def load_tryon_options(data_dir: Path) -> dict[str, Any]:
    """Load configurable Try-On counts & background modes from data/tryon_options.json."""
    opt_path = data_dir / "tryon_options.json"
    if not opt_path.exists():
        opt_path.parent.mkdir(parents=True, exist_ok=True)
        opt_path.write_text(json.dumps(DEFAULT_TRYON_OPTIONS, indent=2, ensure_ascii=False), encoding="utf-8")
        return dict(DEFAULT_TRYON_OPTIONS)
    try:
        raw = json.loads(opt_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "counts" in raw and "backgrounds" in raw:
            return raw
    except Exception:
        pass
    return dict(DEFAULT_TRYON_OPTIONS)


DEFAULT_STUDIO_OPTIONS: dict[str, Any] = {
    "aspect_ratios": [
        {"id": "1:1", "label": "1:1", "description": "1:1 • Vuông"},
        {"id": "16:9", "label": "16:9", "description": "16:9 • Ngang YouTube"},
        {"id": "9:16", "label": "9:16", "description": "9:16 • Dọc Reels/TikTok"},
        {"id": "4:3", "label": "4:3", "description": "4:3 • Cổ điển"},
        {"id": "3:4", "label": "3:4", "description": "3:4 • Dọc Portrait"},
        {"id": "3:2", "label": "3:2", "description": "3:2 • Ảnh máy cơ"},
    ],
    "image_counts": [
        {"value": 1, "label": "1"},
        {"value": 2, "label": "2"},
        {"value": 4, "label": "4"},
    ],
    "image_backgrounds": [
        {"id": "default", "label": "Mặc định", "remove_background": False},
        {"id": "remove", "label": "Tách nền PNG", "remove_background": True},
    ],
    "video_providers": [
        {"id": "auto", "label": "Tự động"},
        {"id": "muse_video", "label": "Muse Video"},
        {"id": "google_veo", "label": "Google Veo"},
        {"id": "external_http", "label": "External HTTP"},
    ],
    "quality_prompt": "ultra sharp focus, high resolution, crisp intricate details, clean natural textures, professional lighting",
    "default_negative_prompt": "blurry, out of focus, low resolution, pixelated, jpeg artifacts, distorted, watermark",
}


def load_studio_options(data_dir: Path) -> dict[str, Any]:
    """Load configurable studio aspect ratios, counts, backgrounds, and providers."""
    opt_path = data_dir / "studio_options.json"
    if not opt_path.exists():
        opt_path.parent.mkdir(parents=True, exist_ok=True)
        opt_path.write_text(json.dumps(DEFAULT_STUDIO_OPTIONS, indent=2, ensure_ascii=False), encoding="utf-8")
        return dict(DEFAULT_STUDIO_OPTIONS)
    try:
        raw = json.loads(opt_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "aspect_ratios" in raw:
            return raw
    except Exception:
        pass
    return dict(DEFAULT_STUDIO_OPTIONS)


DEFAULT_VIDEO_OPTIONS: dict[str, Any] = {
    "durations": [
        {"seconds": 4, "label": "4s", "sub": "Nhanh 4s"},
        {"seconds": 5, "label": "5s", "sub": "Chuẩn"},
        {"seconds": 6, "label": "6s", "sub": "Vừa 6s"},
        {"seconds": 8, "label": "8s", "sub": "Chuẩn 8s"},
        {"seconds": 10, "label": "10s", "sub": "Dài"},
    ],
    "clip_counts": [1, 2, 3, 4],
    "max_reference_images": 6,
    "locks": {
        "character_identity_prompt": "STRICT CHARACTER-IDENTITY LOCK: preserve exact face, hairstyle, outfit, body proportions, and product from reference images",
        "neutral_color_prompt": "NEUTRAL-COLOR LOCK: natural neutral color grading, no yellow cast, no warm tint",
    },
    "prompt_templates": [
        {
            "category": "THIÊN NHIÊN",
            "items": [
                "Flycam bay chậm qua thung lũng trà xanh mướt lúc bình minh, sương tan nhẹ",
                "Dòng suối trong vắt chảy qua ghềnh đá phủ rêu, ánh nắng lấp lánh trên mặt nước",
                "Cánh đồng hoa hướng dương đung đưa nhẹ trong gió chiều vàng ấm",
            ],
        },
        {
            "category": "ĐÔ THỊ",
            "items": [
                "Phố đi bộ về đêm lung linh ánh đèn vàng, dòng người tấp nập chuyển động mượt",
                "Góc quay từ trên cao xuống giao lộ thành phố hiện đại lúc hoàng hôn",
                "Quán cà phê vỉa hè buổi sáng nắng nhẹ, xe cộ lướt qua mờ hậu cảnh",
            ],
        },
        {
            "category": "QUẢNG CÁO",
            "items": [
                "Cận cảnh giọt serum rơi chậm xuống bề mặt nước, gợn sóng lan tỏa ánh sáng studio",
                "Sản phẩm xoay chậm 360 độ trên bệ đá tối giản, ánh sáng viền sắc nét",
                "Ly trà đào cam sả được rót đá lạnh slow motion, hơi nước mát lạnh bốc nhẹ",
            ],
        },
        {
            "category": "HÀNH ĐỘNG",
            "items": [
                "Vận động viên chạy nước rút trên đường đua dưới mưa nhẹ, camera tracking bám sát",
                "Xe mô tô ôm cua trên đèo núi quanh co, góc quay thấp đầy tốc độ",
                "Tàu vũ trụ bay xuyên qua vành đai thiên thạch phát sáng ngoài không gian",
            ],
        },
        {
            "category": "CẢM XÚC",
            "items": [
                "Cô gái mỉm cười nhìn qua khung cửa kính tàu hỏa khi cảnh đồng quê lướt qua",
                "Đôi bạn trẻ cùng đi dạo trên bãi cát vắng lúc hoàng hôn tím dịu",
                "Bàn tay ấm áp nâng tách trà nóng bên cửa sổ ngày mưa rơi nhẹ",
            ],
        },
    ],
}


def load_video_options(data_dir: Path) -> dict[str, Any]:
    """Load configurable video durations, clip counts, locks, and templates."""
    opt_path = data_dir / "video_options.json"
    if not opt_path.exists():
        opt_path.parent.mkdir(parents=True, exist_ok=True)
        opt_path.write_text(json.dumps(DEFAULT_VIDEO_OPTIONS, indent=2, ensure_ascii=False), encoding="utf-8")
        return dict(DEFAULT_VIDEO_OPTIONS)
    try:
        raw = json.loads(opt_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "durations" in raw:
            return raw
    except Exception:
        pass
    return dict(DEFAULT_VIDEO_OPTIONS)
