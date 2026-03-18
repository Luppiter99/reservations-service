FROM python:3.12-slim

WORKDIR /app

# Копируем всё и устанавливаем
COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir .

COPY alembic.ini .
COPY alembic/ alembic/

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn src.adapters.api.app:create_app --factory --host 0.0.0.0 --port 8000"]
