"""
SQLAlchemy: движок (engine), сессии, базовый класс моделей.
Сессия БД отдаётся в эндпоинты через Depends(get_db).
"""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


# Гарантируем существование папки data/ для SQLite-файла.
Path(settings.database_url.replace("sqlite:///", "")).parent.mkdir(parents=True, exist_ok=True)

# Engine — точка подключения к БД.
# check_same_thread=False нужен только для SQLite в FastAPI: разные запросы могут
# приходить из разных потоков, а SQLite по умолчанию проверяет это.
engine_args = {}
if settings.database_url.startswith("sqlite"):
    engine_args["connect_args"] = {"check_same_thread": False}

engine = create_engine(settings.database_url, **engine_args)

# Фабрика сессий. autocommit=False — мы сами решаем, когда commit().
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""
    pass


def get_db():
    """
    Dependency: возвращает сессию БД эндпоинту.
    После завершения запроса сессия закрывается автоматически.

    Использование в эндпоинте:
        def my_endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
