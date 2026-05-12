"""
Схемы для CRUD себестоимостей
"""

from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

class CostCreate(BaseModel):
    """POST/costs"""
    vendor_code: str = Field(min_length=1, max_length=255)
    cost_rub: Decimal = Field(ge=0)


class CostUpdate(BaseModel):
    """PUT/costs/{id}"""
    cost_rub: Decimal = Field(ge=0)

class CostOut(BaseModel):
    """Что отдаём в ответе"""
    id: int
    vendor_code: str
    cost_rub: Decimal
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
