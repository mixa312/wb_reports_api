"""
Pydantic-схемы для пользователя
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserCreate(BaseModel):
    """Тело POST/auth/register"""
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)


class UserLogin(BaseModel):
    """Тело POST/auth/login"""
    email: EmailStr
    password: str


class UserOut(BaseModel):
    """Что отдаём пользователю"""
    id: int
    email: EmailStr
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class WBTokenIn(BaseModel):
    """Тело PUT/auth/me/wb-token"""
    wb_token: str = Field(min_length=10)


class Token(BaseModel):
    """Ответ POST/auth/login: JWT-токен, которым нужно подписывать запросы"""
    access_token: str
    token_type: str = "bearer"
