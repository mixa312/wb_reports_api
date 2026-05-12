"""
Схемы для отчётов и их строк
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict

class ReportFetchRequest(BaseModel):
    """Тело POST/reports/fetch"""
    period_from: date
    period_to: date

class ReportOut(BaseModel):
    """Метаданные отчёта"""
    id: int
    period_from: date
    period_to: date
    rows_count: int
    status: str
    fetched_at: datetime
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class ReportRowOut(BaseModel):
    """Одна строка отчёта"""
    id: int
    rrd_id: Optional[int] = None
    vendor_code: Optional[str] = None
    doc_type: Optional[str] = None
    quantity: Optional[int] = None
    rr_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)



class ReportRowsPage(BaseModel):
    """Постраничный ответ"""
    total: int
    page: int
    size: int
    items: List[ReportRowOut]
