"""Тесты на расчёт метрик и сравнение периодов."""

import json
from datetime import date

from app.models import Report, ReportRow, Cost, User
from tests.conftest import TestSessionLocal


def _seed_user(email: str = "test@example.com") -> int:
    db = TestSessionLocal()
    try:
        return db.query(User).filter(User.email == email).first().id
    finally:
        db.close()


def _make_row(doc_type: str, vendor: str, qty: int, for_pay: float, retail: float) -> str:
    return json.dumps({
        "rrdId": id(object()) % 10**9,
        "vendorCode": vendor,
        "docTypeName": doc_type,
        "quantity": qty,
        "forPay": str(for_pay),
        "retailAmount": str(retail),
        "rrDate": "2026-04-22",
    }, ensure_ascii=False)


def _seed_period(user_id: int, p_from: date, p_to: date, rows: list) -> int:
    db = TestSessionLocal()
    try:
        report = Report(user_id=user_id, period_from=p_from, period_to=p_to,
                        status="ok", rows_count=len(rows))
        db.add(report)
        db.commit()
        db.refresh(report)
        for r in rows:
            db.add(ReportRow(
                report_id=report.id,
                vendor_code=r["vendor"],
                doc_type=r["doc_type"],
                quantity=r["qty"],
                raw_json=_make_row(r["doc_type"], r["vendor"], r["qty"], r["for_pay"], r["retail"]),
            ))
        db.commit()
        return report.id
    finally:
        db.close()


def _seed_cost(user_id: int, vendor: str, cost_rub: float):
    db = TestSessionLocal()
    try:
        db.add(Cost(user_id=user_id, vendor_code=vendor, cost_rub=cost_rub))
        db.commit()
    finally:
        db.close()


def test_compare_single_period(auth_client):
    user_id = _seed_user()
    _seed_cost(user_id, "sku-1", 100.0)
    _seed_period(user_id, date(2026, 4, 21), date(2026, 4, 27), [
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Возврат", "qty": 1, "for_pay": 500, "retail": 1000},
    ])

    r = auth_client.post("/analytics/compare", json={
        "period_from": "2026-04-21",
        "period_to": "2026-04-27",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["current"]["money_to_seller"] == 1000.0
    assert body["current"]["tax_base"] == 2000.0
    assert body["current"]["total_cogs"] == 200.0
    assert body["previous"] is None


def test_compare_with_previous_period(auth_client):
    user_id = _seed_user()
    _seed_cost(user_id, "sku-1", 100.0)

    _seed_period(user_id, date(2026, 4, 21), date(2026, 4, 27), [
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
    ])
    _seed_period(user_id, date(2026, 4, 14), date(2026, 4, 20), [
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
        {"vendor": "sku-1", "doc_type": "Продажа", "qty": 1, "for_pay": 500, "retail": 1000},
    ])

    r = auth_client.post("/analytics/compare", json={
        "period_from": "2026-04-21",
        "period_to": "2026-04-27",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["previous"]["sales_qty_total"] == 2

    delta = body["deltas"]["sales_qty_total"]
    assert delta["delta_abs"] == 1
    assert delta["delta_pct"] == 50.0
