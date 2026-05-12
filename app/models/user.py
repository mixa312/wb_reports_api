"""
Модель пользователя. Один пользователь — одна учётная запись в нашем сервисе.
Связан с reports и costs (один-ко-многим).
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    # Первичный ключ — автоинкремент.
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Email уникальный — по нему ищем при логине.
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # Хеш пароля (никогда не храним пароль в открытом виде!).
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # WB-токен для обращений к Wildberries API от имени этого пользователя.
    # Можно оставить пустым — тогда фетч отчётов работать не будет.
    wb_token: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    # Когда зарегистрирован. server_default=func.now() — БД сама поставит время.
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Связи. cascade="all, delete-orphan" — при удалении пользователя
    # автоматически удаляются и его отчёты с себестоимостями.
    reports: Mapped[List["Report"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    costs: Mapped[List["Cost"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
