"""Строка отчёта = одна операция в отчете WB"""

from typing import Optional
from sqlalchemy import Integer, String, ForeignKey, Text, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class ReportRow(Base):
    __tablename__ = "report_rows"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rrd_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    vendor_code: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    doc_type: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    quantity: Mapped[Optional[int]] = mapped_column(Integer, default=0)
    rr_date: Mapped[Optional[str]] = mapped_column(String(20))
    raw_json: Mapped[str] = mapped_column(Text, nullable=False)
    report: Mapped["Report"] = relationship(back_populates="rows")
