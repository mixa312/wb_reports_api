"""
Сравнение двух периодов.
"""

from datetime import date, timedelta
from typing import Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.models import Report, ReportRow
from app.services.metrics import (
    ReportMetrics,
    compute_metrics_from_rows,
    load_costs_for_user,
)


def previous_period_of(period_from: date, period_to: date) -> Tuple[date, date]:
    """Предыдущий период такой же длины, идущий встык до period_from."""
    length = (period_to - period_from).days + 1
    prev_to = period_from - timedelta(days=1)
    prev_from = prev_to - timedelta(days=length - 1)
    return prev_from, prev_to


def _load_metrics_for_period(
    db: Session, user_id: int, p_from: date, p_to: date, tax_rate: float, costs: Dict[str, float]
) -> Optional[ReportMetrics]:
    """Найти отчёт пользователя за период и посчитать метрики. None если отчёта нет."""
    report = (
        db.query(Report)
        .filter(
            Report.user_id == user_id,
            Report.period_from == p_from,
            Report.period_to == p_to,
        )
        .first()
    )
    if report is None:
        return None

    rows = db.query(ReportRow).filter(ReportRow.report_id == report.id).all()
    return compute_metrics_from_rows(
        rows=rows,
        costs=costs,
        tax_rate=tax_rate,
        period_from=p_from.isoformat(),
        period_to=p_to.isoformat(),
    )


def _delta(curr: float, prev: float) -> dict:
    """Дельта между двумя значениями (₽ и %)."""
    diff = round(curr - prev, 2)
    if prev == 0:
        pct = None
    else:
        pct = round((diff / abs(prev)) * 100, 2)
    return {"current": curr, "previous": prev, "delta_abs": diff, "delta_pct": pct}


def compare_periods(
    db: Session,
    user_id: int,
    period_from: date,
    period_to: date,
    prev_from: Optional[date],
    prev_to: Optional[date],
    tax_rate: float,
) -> dict:
    """
    Главная аналитическая функция.
    1.Загружает метрики текущего периода.
    2.Если предыдущий не задан — вычисляет встык-период.
    3.Загружает метрики предыдущего (если такой отчёт есть).
    4.Считает дельту по каждой числовой метрике.
    5.Формирует сводку по артикулам с дельтой Δ шт.
    """
    costs = load_costs_for_user(db, user_id)

    #Текущий период.
    curr = _load_metrics_for_period(db, user_id, period_from, period_to, tax_rate, costs)
    if curr is None:
        return {"error": "no_current_report"}

    # Предыдущий период: либо явно указан, либо считаем сами.
    if prev_from is None or prev_to is None:
        prev_from, prev_to = previous_period_of(period_from, period_to)
    prev = _load_metrics_for_period(db, user_id, prev_from, prev_to, tax_rate, costs)

    delta_fields = [
        "money_to_seller", "total_logistics", "total_fines", "total_storage",
        "total_withholding", "total_paid_acceptance", "wb_realized_sales",
        "wb_realized_returns", "tax_base", "tax", "total_cogs", "net_profit",
        "sales_qty_total", "returns_qty_total",
    ]

    deltas = {}
    if prev is not None:
        for f in delta_fields:
            deltas[f] = _delta(getattr(curr, f), getattr(prev, f))

    #Сводка по SKU + дельта в штуках.
    sku_summary = []
    if not curr.summary.empty:
        prev_qty_map: Dict[str, float] = {}
        if prev is not None and not prev.summary.empty:
            for _, r in prev.summary.iterrows():
                prev_qty_map[r["Артикул поставщика"]] = float(r["Чистые, шт"])

        for _, r in curr.summary.iterrows():
            vc = r["Артикул поставщика"]
            net_qty = float(r["Чистые, шт"])
            prev_net_qty = prev_qty_map.get(vc) if prev is not None else None
            delta_qty = (net_qty - prev_net_qty) if prev_net_qty is not None else None
            sku_summary.append({
                "vendor_code": vc,
                "sales_qty": float(r["Продажи, шт"]),
                "returns_qty": float(r["Возвраты, шт"]),
                "net_qty": net_qty,
                "cost_rub": float(r["Себестоимость, руб"]),
                "cogs_rub": float(r["Cебестоимость реализованного товара, руб"]),
                "prev_net_qty": prev_net_qty,
                "delta_qty": delta_qty,
            })

    #Метрика - словарь без DataFrame.
    def to_block(m: ReportMetrics) -> dict:
        return {k: v for k, v in m.__dict__.items() if k != "summary"}

    return {
        "current": to_block(curr),
        "previous": to_block(prev) if prev is not None else None,
        "deltas": deltas,
        "sku_summary": sku_summary,
    }
