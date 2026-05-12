"""
Клиент Finance API Wildberries.
"""

import time
from typing import Iterator, Union
import requests

WB_FINANCE_BASE = "https://finance-api.wildberries.ru"
WB_DETAILED_PATH = "/api/finance/v1/sales-reports/detailed"
REQUEST_TIMEOUT = 60
PAGE_LIMIT = 100_000

class WBApiError(Exception): #Ошибка WB API
    pass


class WBClient:
    """Клиент Finance API."""

    def __init__(self, token: str):
        #Чистим токен от пробелов и кавычек
        token = (token or "").strip().strip('"').strip("'")
        if not token:
            raise WBApiError("WB-токен не задан у пользователя.")
        if not token.startswith("eyJ"):
            raise WBApiError(
                f"WB-токен не похож на JWT (начинается с {token[:3]!r}). "
                "Проверь, что скопирован полностью."
            )
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": token,
            "Content-Type": "application/json",
        })

    def _post(self, path: str, body: dict) -> Union[list, dict]:
        url = f"{WB_FINANCE_BASE}{path}"
        for attempt in range(8):
            r = self.session.post(url, json=body, timeout=REQUEST_TIMEOUT)
            if r.status_code == 429:
                wait = int(r.headers.get("X-Ratelimit-Retry", "60"))
                wait = min(max(wait, 30), 90)
                time.sleep(wait)
                continue
            if 500 <= r.status_code < 600:
                time.sleep(2 ** attempt)
                continue
            if r.status_code >= 400:
                raise WBApiError(f"{r.status_code} {r.text[:300]}")
            return r.json()
        raise WBApiError(f"Не удалось получить ответ после 8 попыток: {url}")

    def fetch_detailed(self, date_from: str, date_to: str) -> Iterator[dict]:
        """Получить все строки отчета за период с пагинацией по rrdId."""
        rrd_id = 0
        while True:
            data = self._post(WB_DETAILED_PATH, {
                "dateFrom": date_from,
                "dateTo": date_to,
                "rrdId": rrd_id,
                "limit": PAGE_LIMIT,
            })
            rows = data if isinstance(data, list) else data.get("data") or []
            if not rows:
                break
            for row in rows:
                yield row
            last_rrd = max((r.get("rrdId") or r.get("rrd_id") or 0) for r in rows)
            if last_rrd <= rrd_id or len(rows) < PAGE_LIMIT:
                break
            rrd_id = last_rrd
            time.sleep(0.5)
