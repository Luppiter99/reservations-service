# Reservations Service

Backend-сервис управления резервированием товаров на складе.

## Запуск проекта

```bash
docker-compose up --build
```

API доступен по адресу: http://localhost:8000

Swagger UI: http://localhost:8000/docs

## Запуск тестов

```bash
# Поднять тестовую БД
docker-compose up db -d

# Создать тестовую БД
docker exec -it $(docker-compose ps -q db) psql -U postgres -c "CREATE DATABASE reservations_test;"

# Запустить тесты
pip install -e ".[dev]"
pytest -v
```

## Архитектура

Проект реализован по принципам **гексагональной (чистой) архитектуры** с четырьмя слоями:

### `domain/` — Доменный слой (ядро)
Чистая бизнес-логика без внешних зависимостей. Содержит:
- **entities/** — доменные сущности (Product, Warehouse, Stock, Reservation) как dataclass'ы с бизнес-методами
- **enums.py** — ReservationStatus (NEW → CONFIRMED / CANCELLED)
- **exceptions.py** — доменные ошибки (InsufficientStockError, InvalidStateTransitionError)
- **repositories.py** — абстрактные интерфейсы репозиториев (порты)
- **unit_of_work.py** — абстрактный UnitOfWork

### `application/` — Сервисный слой (use cases)
Оркестрация бизнес-логики. Каждый сервис:
1. Открывает транзакцию через UoW
2. Получает сущности из репозиториев
3. Вызывает методы домена
4. Коммитит или откатывает транзакцию

### `adapters/` — Адаптеры (реализации портов)
- **api/** — FastAPI роуты, Pydantic-схемы, DI
- **persistence/** — SQLAlchemy ORM-модели, реализации репозиториев, UoW
- **observability/** — structlog, prometheus, middleware

### `infrastructure/` — Инфраструктура
- **config.py** — чтение ENV через pydantic-settings
- **database.py** — async engine, session factory

**Направление зависимостей:** adapters → application → domain. Domain ни от чего не зависит.

## Модель данных

| Таблица | Поля | Описание |
|---------|------|----------|
| products | id (UUID PK), sku (unique), name | Справочник товаров |
| warehouses | id (UUID PK), name | Справочник складов |
| stocks | id, product_id (FK→products), warehouse_id (FK→warehouses), available_qty (≥0), reserved_qty (≥0) | Остатки. Unique(product_id, warehouse_id). CHECK constraints гарантируют неотрицательность |
| reservations | id, product_id (FK→products), warehouse_id (FK→warehouses), qty (>0), status, created_at, updated_at | Резервы со статусной машиной. CHECK(qty > 0) |

## Транзакционный подход

Все операции с резервами выполняются внутри транзакции через UnitOfWork:

```
async with uow:
    stock = await uow.stocks.get_for_update(...)  # SELECT ... FOR UPDATE
    stock.reserve(qty)                              # бизнес-проверка
    await uow.stocks.update(stock)
    reservation = await uow.reservations.add(...)
    await uow.commit()                              # атомарный коммит
```

- **Начало транзакции:** `async with uow` создаёт сессию; транзакция начинается автоматически при первой DB-операции (autobegin)
- **Коммит:** явный `await uow.commit()`
- **Откат:** `rollback()` вызывается ВСЕГДА в `__aexit__`. `commit()` — единственный способ зафиксировать данные. Если commit не вызван — изменения откатятся

## Выбор уровня изоляции

Используется **READ COMMITTED** + **SELECT ... FOR UPDATE**.

Уровень изоляции **явно задан в коде** (`src/infrastructure/database.py`):
```python
execution_options={"isolation_level": "READ COMMITTED"}
```

**Где применяется FOR UPDATE:**
- `stocks` — при создании/подтверждении/отмене резерва (защита от перерезервирования)
- `reservations` — при confirm/cancel (защита от двойного подтверждения/отмены)

**Почему не SERIALIZABLE:**
- `FOR UPDATE` блокирует конкретную строку, что достаточно для защиты от race condition
- SERIALIZABLE заблокировал бы больше, чем нужно, и потребовал бы retry-логику для serialization failures
- Для данного сценария (конкурентный доступ к одной строке) `FOR UPDATE` — точечное и эффективное решение

**Как это работает при конкурентном резервировании:**
1. Первый запрос делает `SELECT ... FOR UPDATE` на строку Stock — строка заблокирована
2. Второй запрос тоже делает `SELECT ... FOR UPDATE` — ждёт, пока первый завершит транзакцию
3. После коммита первого запроса второй видит обновлённые данные и корректно проверяет остаток

**Как это работает при конкурентном confirm/cancel:**
1. Первый запрос делает `SELECT ... FOR UPDATE` на строку Reservation — строка заблокирована
2. Второй запрос ждёт, видит уже обновлённый статус → идемпотентная ветка (changed=False)

**Защита на уровне БД:**
- `CHECK (available_qty >= 0)` и `CHECK (reserved_qty >= 0)` на stocks — база не даст уйти в минус
- `CHECK (qty > 0)` на reservations — нельзя создать резерв с нулевым или отрицательным количеством
- `FOREIGN KEY` на products/warehouses — нельзя создать stock или резерв на несуществующий товар/склад

**Защита на уровне домена:**
- `Stock.__post_init__` запрещает создание с `available_qty < 0` или `reserved_qty < 0`
- `Reservation.__post_init__` запрещает создание с `qty <= 0`
- `Stock.reserve()`, `release()`, `confirm()` валидируют входные данные перед изменением состояния

## Observability

### Логи
- Структурированные JSON-логи через **structlog**
- Каждый запрос логируется (method, path, status, duration)
- Бизнес-события: reservation_created, reservation_confirmed, reservation_cancelled
- Correlation через **X-Request-ID** (генерируется или берётся из заголовка)

### Метрики
- `http_requests_total` — счётчик HTTP-запросов по method/endpoint/status
- `http_request_duration_seconds` — гистограмма latency
- `reservations_created_total` — успешные резервирования
- `reservations_confirmed_total`, `reservations_cancelled_total` — (только при реальном изменении статуса)
- `reservations_failed_total` — неуспешные попытки резервирования (любая причина)
- `reservation_conflicts_total` — конфликты при конкурентном доступе (подмножество failed)
- Endpoint: `GET /metrics` (формат Prometheus)
- Метрики используют шаблоны роутов (`/reservations/{reservation_id}/confirm`), а не реальные URL с UUID — защита от unbounded cardinality

### Healthcheck
- `GET /health` → `{"status": "ok"}` (200) или `{"status": "unavailable"}` (503) если PostgreSQL недоступен

## Допущения и ограничения

1. Аутентификация/авторизация не реализованы (вне scope текущей версии)
2. Миграции через Alembic выполняются при старте контейнера
3. Endpoint `/reports/reservations` принимает CSV двумя способами: multipart upload (`file`) или путь к файлу на сервере (`csv_path`). CSV должен содержать колонки: `sku`, `warehouse_id`, `qty`, `status`. Обработка pandas выполняется в отдельном потоке (`asyncio.to_thread`)
4. Идемпотентность реализована на уровне confirm/cancel (повторный вызов не ломает данные и не искажает метрики)
5. Каждый use case работает в собственной транзакции (через отдельный UoW). Комбинирование нескольких use cases в одной транзакции не поддерживается — в текущей реализации не требуется
6. Уровень изоляции READ COMMITTED задан явно в коде (`database.py`), а не только через дефолт PostgreSQL
7. Параметр `csv_path` предполагает использование в доверенной среде. В продакшене необходима валидация пути (защита от path traversal)
