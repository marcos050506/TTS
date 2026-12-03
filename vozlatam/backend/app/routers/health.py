from fastapi import APIRouter, Depends
from app.config import settings
from app.engines.factory import get_engine
from app.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
async def health_check():
    """Health check del backend y del motor de síntesis."""
    engine = get_engine()
    return HealthResponse(
        status="ok" if engine.is_ready() else "degraded",
        engine=settings.engine,
        engine_ready=engine.is_ready(),
        version="1.0.0",
    )