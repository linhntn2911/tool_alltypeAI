"""Product Review AI Studio (Review Affiliate) REST API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["product-review"])


class ProductAnalyzeImageRequest(BaseModel):
    image_b64: str = ""
    category_id: str = "home_appliances"
    prod_name: str = ""


class ProductStylesRequest(BaseModel):
    category_id: str = "home_appliances"
    category_label: str = "Đồ gia dụng"
    prod_name: str = ""
    interaction_mode: str = "hold"
    custom_bg_desc: str = ""
    product_b64: str = ""
    inner_product_b64: str = ""
    model_b64: str = ""
    bg_b64: str = ""


class ProductScriptRequest(BaseModel):
    project_id: str | None = None
    category_id: str = "home_appliances"
    category_label: str = "Đồ gia dụng"
    prod_name: str = "Sản phẩm"
    style_id: str = "tiktok_fast"
    dialogue_region: str = "nam"
    include_model: bool = True
    pov_hands_only: bool = False
    preserve_packaging_labels: bool = True
    interaction_mode: str = "hold"
    scene_count: int = 4


class ProductRewriteDialogueRequest(BaseModel):
    prod_name: str = "Sản phẩm"
    current_dialogue: str = Field(..., min_length=1)
    duration: int = 6
    dialogue_region: str = "nam"
    mode: str = "fit"


class ProductImageRequest(BaseModel):
    image_prompt: str = Field(..., min_length=1)
    product_b64: str = ""
    inner_product_b64: str = ""
    model_b64: str = ""
    bg_b64: str = ""
    include_model: bool = True
    pov_hands_only: bool = False
    preserve_packaging_labels: bool = True
    aspect_ratio: str = "9:16"


class MergeProductVideosRequest(BaseModel):
    project_id: str | None = None
    video_urls: list[str] = Field(default_factory=list)
    scene_video_asset_ids: list[str] = Field(default_factory=list)
    dialogues: list[str] | str = ""
    dub_mode: str = "vieneu"
    voice_id: str = "ngoc_north"
    ratio: str = "9:16"


@router.get("/studio/api/product/options")
async def get_product_options(request: Request) -> dict[str, Any]:
    return request.app.state.product_review.get_options()


@router.post("/studio/api/gemini/product/analyze-image")
async def analyze_product_image(body: ProductAnalyzeImageRequest, request: Request) -> dict[str, Any]:
    return await request.app.state.product_review.analyze_image(
        image_b64=body.image_b64,
        category_id=body.category_id,
        prod_name=body.prod_name,
    )


@router.post("/studio/api/gemini/product/generate-styles")
@router.get("/studio/api/gemini/product/generate-styles")
async def generate_product_styles(request: Request, body: ProductStylesRequest | None = None) -> list[dict[str, Any]]:
    b = body or ProductStylesRequest()
    return await request.app.state.product_review.generate_styles(
        category_id=b.category_id,
        category_label=b.category_label,
        prod_name=b.prod_name,
        interaction_mode=b.interaction_mode,
        custom_bg_desc=b.custom_bg_desc,
        product_b64=b.product_b64,
        inner_product_b64=b.inner_product_b64,
        model_b64=b.model_b64,
        bg_b64=b.bg_b64,
    )


@router.post("/studio/api/gemini/product/generate-script")
async def generate_product_script(body: ProductScriptRequest, request: Request) -> dict[str, Any]:
    return await request.app.state.product_review.generate_script(
        project_id=body.project_id,
        category_id=body.category_id,
        category_label=body.category_label,
        prod_name=body.prod_name,
        style_id=body.style_id,
        dialogue_region=body.dialogue_region,
        include_model=body.include_model,
        pov_hands_only=body.pov_hands_only,
        preserve_packaging_labels=body.preserve_packaging_labels,
        interaction_mode=body.interaction_mode,
        scene_count=body.scene_count,
    )


@router.post("/studio/api/gemini/product/rewrite-dialogue")
async def rewrite_product_dialogue(body: ProductRewriteDialogueRequest, request: Request) -> dict[str, str]:
    rewritten = await request.app.state.product_review.rewrite_dialogue(
        prod_name=body.prod_name,
        current_dialogue=body.current_dialogue,
        duration=body.duration,
        dialogue_region=body.dialogue_region,
        mode=body.mode,
    )
    return {"dialogue": rewritten}


@router.post("/studio/api/gemini/product/generate-image")
async def generate_product_scene_image(body: ProductImageRequest, request: Request) -> dict[str, Any]:
    try:
        return await request.app.state.product_review.generate_scene_image(
            image_prompt=body.image_prompt,
            product_b64=body.product_b64,
            inner_product_b64=body.inner_product_b64,
            model_b64=body.model_b64,
            bg_b64=body.bg_b64,
            include_model=body.include_model,
            pov_hands_only=body.pov_hands_only,
            preserve_packaging_labels=body.preserve_packaging_labels,
            aspect_ratio=body.aspect_ratio,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/studio/api/product/merge-videos")
async def merge_product_videos(body: MergeProductVideosRequest, request: Request) -> dict[str, Any]:
    try:
        return await request.app.state.product_review.merge_product_videos(
            project_id=body.project_id,
            video_urls=body.video_urls,
            scene_video_asset_ids=body.scene_video_asset_ids,
            dialogues=body.dialogues,
            dub_mode=body.dub_mode,
            voice_id=body.voice_id,
            ratio=body.ratio,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
