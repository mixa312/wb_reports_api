"""Тесты на работу с отчётами."""

from datetime import date

from app.models import Report, User
from tests.conftest import TestSessionLocal


def test_list_empty(auth_client):
    r = auth_client.get("/reports")
    assert r.status_code == 200
    assert r.json() == []


def test_fetch_without_wb_token(auth_client):
    """Без сохранённого WB-токена /reports/fetch возвращает 400."""
    r = auth_client.post("/reports/fetch", json={
        "period_from": "2026-04-21",
        "period_to": "2026-04-27",
    })
    assert r.status_code == 400
