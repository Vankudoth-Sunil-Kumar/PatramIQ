"""Health, configuration, and Patram connectivity endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.services.patram_client import PatramClient

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
def system_health(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Return honest database, API, and Patram connectivity status."""
    db_ok = True
    db_error = None
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        db_ok = False
        db_error = str(exc)

    patram_status = PatramClient(settings).check_connectivity().model_dump()
    gpu_info: dict = {"cuda_available": False, "gpu_name": None, "torch_version": None}
    try:
        import torch

        gpu_info["torch_version"] = torch.__version__
        gpu_info["cuda_available"] = bool(torch.cuda.is_available())
        if gpu_info["cuda_available"]:
            gpu_info["gpu_name"] = torch.cuda.get_device_name(0)
    except Exception:
        pass

    return {
        "status": "healthy" if db_ok else "degraded",
        "database": {"healthy": db_ok, "error": db_error},
        "patram": patram_status,
        "hardware": gpu_info,
        "config": settings.safe_public_summary(),
    }
