"""
Точка входа FastAPI-приложения.

Запуск в разработке:
    uvicorn app.main:app --reload

Документация:
    http://localhost:8000/docs    — Swagger UI
    http://localhost:8000/redoc   — ReDoc
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
# Импорт моделей нужен, чтобы Base.metadata.create_all() знал про все таблицы.
from app import models  # noqa: F401
from app.routers import analytics, auth, costs, reports


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Что выполнить при старте/остановке приложения.
    Здесь — создаём таблицы в БД (если ещё нет).
    """
    Base.metadata.create_all(bind=engine)
    yield
    # На выключении ничего не делаем.


app = FastAPI(
    title="WB Reports API",
    description=(
        "REST-сервис для еженедельной финансовой аналитики на Wildberries. "
        "Загружает финдетализацию из WB API, считает метрики, "
        "сравнивает периоды между собой."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/", tags=["root"])
def root():
    """Health-check + ссылки на документацию."""
    return {
        "service": "WB Reports API",
        "docs": "/docs",
        "redoc": "/redoc",
    }


# Подключаем все роутеры.
app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(costs.router)
app.include_router(analytics.router)
