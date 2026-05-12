"""
Модель отчёта о реализации за конкретный период.
Каждый отчёт принадлежит одному пользователю и содержит много строк (ReportRow).
"""

from datetime import datetime, date
from typing import List

from sqlalchemy import Integer, String, Date, DateTime, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    # Связь: один пользователь — много отчётов. Уникальность периода в рамках юзера.
    __table_args__ = (
        UniqueConstraint("user_id", "period_from", "period_to", name="uq_user_period"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # FK на пользователя. ondelete="CASCADE" — при удалении юзера отчёты удаляются.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Границы периода отчёта.
    period_from: Mapped[date] = mapped_column(Date, nullable=False)
    period_to: Mapped[date] = mapped_column(Date, nullable=False)

    # Сколько строк успешно загружено.
    rows_count: Mapped[int] = mapped_column(Integer, default=0)

    # Статус: pending / ok / error.
    status: Mapped[str] = mapped_column(String(20), default="pending")

    # Сообщение об ошибке, если статус error.
    error: Mapped[str] = mapped_column(String(1000), nullable=True)

    # Когда отчёт был загружен из WB API.
    fetched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Обратные связи — с одного юзера и со многими строками.
    user: Mapped["User"] = relationship(back_populates="reports")
    rows: Mapped[List["ReportRow"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
