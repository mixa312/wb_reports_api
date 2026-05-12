# WB Reports API

REST-сервис на FastAPI для еженедельной финансовой аналитики продавцов Wildberries. Загружает финдетализацию из WB API, считает метрики (к перечислению, налог, COGS, чистая прибыль), сравнивает периоды между собой.

**Автор:** Михаил Мандра, mandra.mb@phystech.edu

## Зачем

Wildberries каждый понедельник публикует финансовый отчёт о реализации за прошедшую неделю — продажи, возвраты, штрафы, логистика, удержания. Чтобы вычислить из этого чистую прибыль, обычно сидят в Excel несколько часов. Этот сервис делает то же самое автоматически: продавец сохраняет свой WB-токен, и одним запросом получает структурированную сводку с метриками, сравнением с предыдущей неделей и разбивкой по артикулам.

## Стек

- **Python 3.9+**
- **FastAPI** — REST-фреймворк
- **SQLAlchemy 2.0** — ORM
- **SQLite** — хранилище (миграции не нужны, файл создаётся автоматически)
- **Pydantic v2** — валидация запросов/ответов
- **PyJWT + passlib (bcrypt)** — аутентификация
- **pytest + TestClient** — тесты
- **pandas** — расчёт метрик по строкам отчёта

## Запуск

```bash
cd wb_reports_api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
# скопировать вывод в SECRET_KEY в .env

uvicorn app.main:app --reload
```

Открыть Swagger: <http://localhost:8000/docs>

## Тесты и pylint

```bash
pytest          # 10 passed
pylint app      # 8.94/10
```

## Использование (через Swagger)

1. `POST /auth/register` — создать аккаунт
2. `POST /auth/login` → скопировать `access_token` → нажать **Authorize** в правом верхнем углу
3. `PUT /auth/me/wb-token` — сохранить свой WB-токен (категория Finance)
4. `POST /costs` — завести себестоимости артикулов
5. `POST /reports/fetch` — загрузить отчёт WB за период
6. `POST /analytics/compare` — главный эндпоинт: метрики + сравнение с прошлым периодом

## Структура

```
app/
├── main.py          FastAPI-приложение
├── config.py        настройки из .env
├── database.py      SQLAlchemy engine + сессии
├── models/          ORM (User, Report, ReportRow, Cost — 4 связанные таблицы)
├── schemas/         Pydantic-схемы запросов/ответов
├── auth/            bcrypt + JWT + dependency get_current_user
├── routers/         эндпоинты: auth, reports, costs, analytics
└── services/        бизнес-логика: WB API клиент, расчёт метрик, сравнение
tests/               10 тестов на TestClient
```

## Модель данных

Четыре связанные таблицы:

```
users ──< reports ──< report_rows
   │
   └──< costs
```

- `users` — учётка сервиса (email, пароль, WB-токен)
- `reports` — отчёт за период, FK → users
- `report_rows` — строки отчёта, FK → reports
- `costs` — себестоимость по артикулам, FK → users, UNIQUE(user_id, vendor_code)

## Эндпоинты

| Метод | URL | Описание | Auth |
|---|---|---|---|
| POST | `/auth/register` | Регистрация | — |
| POST | `/auth/login` | Логин → JWT | — |
| GET | `/auth/me` | Профиль | ✅ |
| PUT | `/auth/me/wb-token` | Сохранить WB-токен | ✅ |
| POST | `/costs` | Создать себестоимость | ✅ |
| GET | `/costs` | Список своих себестоимостей | ✅ |
| GET | `/costs/{id}` | Получить | ✅ |
| PUT | `/costs/{id}` | Обновить | ✅ |
| DELETE | `/costs/{id}` | Удалить | ✅ |
| POST | `/reports/fetch` | Загрузить отчёт из WB API | ✅ |
| GET | `/reports` | Список своих отчётов | ✅ |
| GET | `/reports/{id}` | Метаданные отчёта | ✅ |
| DELETE | `/reports/{id}` | Удалить отчёт | ✅ |
| GET | `/reports/{id}/rows` | Строки отчёта (пагинация) | ✅ |
| **POST** | **`/analytics/compare`** | **Расчёт метрик + сравнение периодов** | ✅ |

## Бизнес-логика

`POST /analytics/compare` — не CRUD, а аналитический эндпоинт. На входе период, на выходе:
- 17 финансовых метрик за указанный период
- те же 17 метрик за предыдущий период (вычисляется встык)
- дельты по каждой метрике (₽ и %)
- сводка по артикулам с разницей в штуках

Алгоритмическая часть: `app/services/metrics.py` (расчёт по DataFrame) + `app/services/comparison.py` (сравнение периодов).
