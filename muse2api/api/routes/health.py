"""Health check route."""

from fastapi import APIRouter

from muse2api.api.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/healthz", response_model=HealthResponse)
async def healthz() -> HealthResponse:
    """Return service health status."""
    return HealthResponse()
