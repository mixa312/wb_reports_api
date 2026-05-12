"""
Расчёт метрик
"""

from dataclasses import dataclass, field
from typing import Dict, Iterable, Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.models import ReportRow, Cost
from app.services import COLUMN_CONSTS as consts
from app.services.api_field_map import rename_to_ru


def _to_numeric_safe(s: pd.Series) -> pd.Series:
    """Строковые суммы из API -> float"""
    return (
        s.astype(str)
         .str.replace(" ", "", regex=False)
         .str.replace(" ", "", regex=False)
         .str.replace(",", ".", regex=False)
         .pipe(pd.to_numeric, errors="coerce")
    )


def _coerce_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Привести все денежные колонки к числам"""
    money_cols = [
        consts.TO_SELLER_COL, consts.DELIVERY_SERVICE_COL, consts.FINES_COL,
        consts.WB_REWARD_ADJ_COL, consts.TRANSPORT_COMP_COL, consts.STORAGE_COL,
        consts.WITHHOLD_COL, consts.PAID_ACCEPTANCE,
        consts.COFIN_DISCOUNT_COL, consts.LOYALTY_COMP_COL,
        consts.LOYALTY_COST_COL, consts.LOYALTY_POINTS_COL, consts.WB_REALIZED_COL,
        consts.RETAIL_PRICE_COL, consts.DISCOUNTED_PRICE_COL,
    ]
    for c in money_cols:
        if c in df.columns:
            df[c] = _to_numeric_safe(df[c])
    if consts.QTY_COL in df.columns:
        df[consts.QTY_COL] = pd.to_numeric(df[consts.QTY_COL], errors="coerce").fillna(0)
    return df


@dataclass
class ReportMetrics:
    """Контейнер с результатами расчёта"""
    period_from: str = ""
    period_to: str = ""
    money_to_seller: float = 0.0
    total_logistics: float = 0.0
    total_fines: float = 0.0
    total_storage: float = 0.0
    total_withholding: float = 0.0
    total_paid_acceptance: float = 0.0
    total_wb_reward_adj: float = 0.0
    total_transport_costs: float = 0.0
    total_discount_cofin: float = 0.0
    total_loyalty_cost: float = 0.0
    total_loyalty_points: float = 0.0
    wb_realized_sales: float = 0.0
    wb_realized_returns: float = 0.0
    tax_base: float = 0.0
    tax: float = 0.0
    total_cogs: float = 0.0
    net_profit: float = 0.0
    sales_qty_total: float = 0.0
    returns_qty_total: float = 0.0
    summary: pd.DataFrame = field(default_factory=pd.DataFrame)


def _rows_to_dataframe(rows: Iterable[ReportRow]) -> pd.DataFrame:
    """ORM-строки - DataFrame с русскими именами колонок"""
    import json
    records = []
    for r in rows:
        try:
            records.append(json.loads(r.raw_json))
        except (ValueError, TypeError):
            continue
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame.from_records(records)
    return rename_to_ru(df)


def compute_metrics_from_rows(
    rows: Iterable[ReportRow],
    costs: Dict[str, float],
    tax_rate: float,
    period_from: str = "",
    period_to: str = "",
) -> ReportMetrics:
    """
    Главная функция расчёта.
    rows — ORM-объекты ReportRow за период.
    costs — словарь {vendor_code: cost_rub} (из таблицы Cost этого пользователя).
    """
    df = _rows_to_dataframe(rows)
    if df.empty:
        return ReportMetrics(period_from=period_from, period_to=period_to)

    df = _coerce_numeric_columns(df)

    #Маски строк продаж и строк возвратов.
    sales_mask = df[consts.DOC_COL].isin([consts.SALE]) if consts.DOC_COL in df.columns else pd.Series([False] * len(df))
    returns_mask = df[consts.DOC_COL].isin([consts.RETURN]) if consts.DOC_COL in df.columns else pd.Series([False] * len(df))

    def get_sum(col: str) -> float:
        return round(df[col].sum(), 2) if col in df.columns else 0.0

    def get_sum_masked(mask, col: str) -> float:
        return round(df.loc[mask, col].sum(), 2) if col in df.columns else 0.0

    total_sales_to_seller = get_sum_masked(sales_mask, consts.TO_SELLER_COL)
    total_return = get_sum_masked(returns_mask, consts.TO_SELLER_COL)
    total_logistics = get_sum(consts.DELIVERY_SERVICE_COL)
    total_fines = get_sum(consts.FINES_COL)
    total_wb_reward_adj = get_sum(consts.WB_REWARD_ADJ_COL)
    total_transport_costs = get_sum(consts.TRANSPORT_COMP_COL)
    total_storage = get_sum(consts.STORAGE_COL)
    total_withholding = get_sum(consts.WITHHOLD_COL)
    total_paid_acceptance = get_sum(consts.PAID_ACCEPTANCE)
    total_discount_cofin = get_sum(consts.COFIN_DISCOUNT_COL)
    total_loyalty_cost = get_sum(consts.LOYALTY_COST_COL)
    total_loyalty_points = get_sum(consts.LOYALTY_POINTS_COL)

    money_to_seller = round(
        total_sales_to_seller - total_return
        - total_logistics - total_fines
        - total_wb_reward_adj - total_storage
        - total_withholding - total_paid_acceptance
        - total_discount_cofin - total_loyalty_cost
        - total_loyalty_points,
        2,
    )

    #Сводка по артикулам
    sales_qty = (
        df.loc[sales_mask].groupby(consts.SKU_COL)[consts.QTY_COL].sum().rename("Продажи, шт")
        if consts.SKU_COL in df.columns else pd.Series(dtype=float)
    )
    returns_qty = (
        df.loc[returns_mask].groupby(consts.SKU_COL)[consts.QTY_COL].sum().rename("Возвраты, шт")
        if consts.SKU_COL in df.columns else pd.Series(dtype=float)
    )
    summary = pd.concat([sales_qty, returns_qty], axis=1).fillna(0).reset_index()

    if not summary.empty:
        summary = summary[summary[consts.SKU_COL].astype(str).str.strip() != ""].reset_index(drop=True)
        summary["Чистые, шт"] = summary["Продажи, шт"] - summary["Возвраты, шт"]
        #Себестоимость подтягиваем из словаря (передан снаружи)
        summary["Себестоимость, руб"] = summary[consts.SKU_COL].map(costs).fillna(0.0)
        summary["Cебестоимость реализованного товара, руб"] = (
            summary["Себестоимость, руб"] * summary["Чистые, шт"]
        ).round(2)
        total_cogs = round(summary["Cебестоимость реализованного товара, руб"].sum(), 2)
        sales_qty_total = float(summary["Продажи, шт"].sum())
        returns_qty_total = float(summary["Возвраты, шт"].sum())
    else:
        total_cogs = 0.0
        sales_qty_total = 0.0
        returns_qty_total = 0.0

    wb_realized_sales = get_sum_masked(sales_mask, consts.WB_REALIZED_COL)
    wb_realized_returns = get_sum_masked(returns_mask, consts.WB_REALIZED_COL)
    tax_base = round(wb_realized_sales - wb_realized_returns, 2)
    tax = round(tax_base * tax_rate, 2)

    net_profit = round(money_to_seller - total_cogs - tax, 2)

    return ReportMetrics(
        period_from=period_from,
        period_to=period_to,
        money_to_seller=money_to_seller,
        total_logistics=total_logistics,
        total_fines=total_fines,
        total_storage=total_storage,
        total_withholding=total_withholding,
        total_paid_acceptance=total_paid_acceptance,
        total_wb_reward_adj=total_wb_reward_adj,
        total_transport_costs=total_transport_costs,
        total_discount_cofin=total_discount_cofin,
        total_loyalty_cost=total_loyalty_cost,
        total_loyalty_points=total_loyalty_points,
        wb_realized_sales=wb_realized_sales,
        wb_realized_returns=wb_realized_returns,
        tax_base=tax_base,
        tax=tax,
        total_cogs=total_cogs,
        net_profit=net_profit,
        sales_qty_total=sales_qty_total,
        returns_qty_total=returns_qty_total,
        summary=summary,
    )


def load_costs_for_user(db: Session, user_id: int) -> Dict[str, float]:
    """Загрузить {vendor_code: cost_rub} для пользователя"""
    items = db.query(Cost).filter(Cost.user_id == user_id).all()
    return {c.vendor_code: float(c.cost_rub) for c in items}
