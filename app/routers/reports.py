import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth.deps import get_current_user
from app.database import get_db
from app.models import Report, ReportRow, User
from app.schemas.report import (
    ReportFetchRequest,
    ReportOut,
    ReportRowOut,
    ReportRowsPage,
)
from app.services.wb_api import WBApiError, WBClient


router = APIRouter(prefix="/reports", tags=["reports"])

@router.post("/fetch", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def fetch_report(
    payload: ReportFetchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    #Загрузить отчёт из WB API за период и сохранить в БД.
    if not user.wb_token:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "WB-токен не задан. Сохрани его через PUT /auth/me/wb-token.",
        )
    if payload.period_to < payload.period_from:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "period_to должен быть >= period_from")

    #Создаём отчёт со статусом pending.
    report = Report(
        user_id=user.id,
        period_from=payload.period_from,
        period_to=payload.period_to,
        status="pending",
    )
    db.add(report)
    try:
        db.commit()
    except IntegrityError:
        #Уже есть отчёт за этот период.
        db.rollback()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Отчёт за этот период уже существует. Удали его, чтобы перезагрузить.",
        )
    db.refresh(report)

    #Тянем из WB.
    try:
        client = WBClient(user.wb_token)
        rows_iter = client.fetch_detailed(
            payload.period_from.isoformat(),
            payload.period_to.isoformat(),
        )
        n = 0
        for row in rows_iter:
            db.add(ReportRow(
                report_id=report.id,
                rrd_id=row.get("rrdId") or row.get("rrd_id"),
                vendor_code=row.get("vendorCode") or row.get("saName"),
                doc_type=row.get("docTypeName"),
                quantity=row.get("quantity"),
                rr_date=row.get("rrDate") or row.get("rrDt"),
                raw_json=json.dumps(row, ensure_ascii=False),
            ))
            n += 1
        report.rows_count = n
        report.status = "ok"
        db.commit()
        db.refresh(report)
    except WBApiError as e:
        report.status = "error"
        report.error = str(e)[:1000]
        db.commit()
        db.refresh(report)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"WB API: {e}")

    return report


@router.get("", response_model=List[ReportOut])
def list_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.period_from.desc())
        .all()
    )


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if report is None or report.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")
    return report


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if report is None or report.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")
    db.delete(report)
    db.commit()
    return None


@router.get("/{report_id}/rows", response_model=ReportRowsPage)
def list_rows(
    report_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=500),
    doc_type: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.get(Report, report_id)
    if report is None or report.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")

    q = db.query(ReportRow).filter(ReportRow.report_id == report_id)
    if doc_type is not None:
        q = q.filter(ReportRow.doc_type == doc_type)

    total = q.count()
    items = q.order_by(ReportRow.rrd_id).offset((page - 1) * size).limit(size).all()
    return ReportRowsPage(total=total, page=page, size=size, items=items)
