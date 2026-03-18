"""Use case: построение агрегированного отчёта по резервам из CSV.

Принимает CSV, парсит через pandas, возвращает агрегаты:
  - количество резервов по статусам
  - суммарный объём по складам
  - топ SKU по количеству резервирования
"""

import asyncio
from dataclasses import dataclass
from io import BytesIO

import pandas as pd


@dataclass
class ReservationReport:
    by_status: dict[str, int]
    by_warehouse: dict[str, int]
    top_skus: list[dict]


REQUIRED_COLUMNS = {"sku", "warehouse_id", "qty", "status"}


def _process_csv(csv_content: bytes) -> ReservationReport:
    """Синхронная обработка CSV через pandas. Вызывается в отдельном потоке."""
    df = pd.read_csv(BytesIO(csv_content))

    # Валидация колонок
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"В CSV отсутствуют обязательные колонки: {', '.join(sorted(missing))}")

    # qty должен быть числовым
    df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
    if df["qty"].isna().any():
        raise ValueError("Колонка 'qty' содержит нечисловые значения")

    # Количество резервов по статусам
    by_status = {str(k): int(v) for k, v in df["status"].value_counts().items()}

    # Суммарный объём по складам
    by_warehouse = {
        str(k): int(v)
        for k, v in df.groupby("warehouse_id")["qty"].sum().items()
    }

    # Топ-10 SKU по суммарному количеству резервирования
    top_skus_df = (
        df.groupby("sku")["qty"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    top_skus = [
        {"sku": str(row["sku"]), "qty": int(row["qty"])}
        for _, row in top_skus_df.iterrows()
    ]

    return ReservationReport(
        by_status=by_status,
        by_warehouse=by_warehouse,
        top_skus=top_skus,
    )


class ReportService:
    async def build_report(self, csv_content: bytes) -> ReservationReport:
        """Запускает pandas в отдельном потоке, чтобы не блокировать event loop."""
        return await asyncio.to_thread(_process_csv, csv_content)
