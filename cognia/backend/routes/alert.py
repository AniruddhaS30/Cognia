from fastapi import APIRouter

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/health")
def alert_health() -> dict:
    return {"status": "ready", "transport": "email_stub"}
