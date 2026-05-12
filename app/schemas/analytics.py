"""
Схемы для аналитики
"""
from datetime import date
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class CompareRequest(BaseModel):
    period_from: date
    period_to: date
    prev_period_from: Optional[date] = None
    prev_period_to: Optional[date] = None
    tax_rate: Optional[float] = Field(default=None, ge=0, le=1)

class MetricsBlock(BaseModel):
    """Все числовые итоги периода"""
    period_from: date
    period_to: date
    money_to_seller: float
    total_logistics: float
    total_fines: float
    total_storage: float
    total_withholding: float
    total_paid_acceptance: float
    total_wb_reward_adj: float
    total_transport_costs: float
    total_discount_cofin: float
    total_loyalty_cost: float
    total_loyalty_points: float
    wb_realized_sales: float
    wb_realized_returns: float
    tax_base: float
    tax: float
    total_cogs: float
    net_profit: float
    sales_qty_total: float
    returns_qty_total: float

class SkuRow(BaseModel):
    """Сводка по артикулу"""
    vendor_code: str
    sales_qty: float
    returns_qty: float
    net_qty: float
    cost_rub: float
    cogs_rub: float
    prev_net_qty: Optional[float] = None
    delta_qty: Optional[float] = None

class DeltaItem(BaseModel):
    """Дельта одной метрики между периодами"""
    current: float
    previous: float
    delta_abs: float
    delta_pct: Optional[float] = None  # None - деление на ноль

class CompareResponse(BaseModel):
    """Ответ POST /analytics/compare"""
    current: MetricsBlock
    previous: Optional[MetricsBlock] = None
    deltas: Dict[str, DeltaItem] = {}
    sku_summary: List[SkuRow]
