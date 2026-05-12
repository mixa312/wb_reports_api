#Аналитика

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth.deps import get_current_user
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas.analytics import CompareRequest, CompareResponse
from app.services.comparison import compare_periods

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.post("/compare", response_model=CompareResponse)
def compare(
    payload: CompareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """метрики и дельту к предыдущему периоду"""
    tax_rate = payload.tax_rate if payload.tax_rate is not None else settings.default_tax_rate

    result = compare_periods(
        db=db,
        user_id=user.id,
        period_from=payload.period_from,
        period_to=payload.period_to,
        prev_from=payload.prev_period_from,
        prev_to=payload.prev_period_to,
        tax_rate=tax_rate,
    )

    if result.get("error") == "no_current_report":
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "За этот период нет загруженного отчёта. Сначала POST /reports/fetch.",
        )

    return result
