### `app/routes/health.py`
# **Job:** Handles `GET /health`.
# **Example:** A request returns `{"status": "ok"}` with HTTP 200.



"""Handles GET /health."""
from fastapi import APIRouter

from app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")
