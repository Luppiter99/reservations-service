"""POST /reports/reservations — загрузка CSV-файла или указание пути к CSV."""

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, File
from pandas.errors import EmptyDataError, ParserError

from src.adapters.api.schemas import ReportResponse
from src.adapters.api.dependencies import get_report_service
from src.application.report_service import ReportService

router = APIRouter(tags=["reports"])


@router.post("/reports/reservations", response_model=ReportResponse)
async def build_reservation_report(
    file: UploadFile | None = File(None),
    csv_path: str | None = Form(None),
    service: ReportService = Depends(get_report_service),
):
    """Принимает CSV-файл (multipart upload) или путь к CSV на сервере."""
    if file and file.filename:
        if not file.filename.endswith(".csv"):
            raise HTTPException(status_code=400, detail="Ожидается CSV-файл")
        content = await file.read()
    elif csv_path:
        path = Path(csv_path).resolve()
        # Нормализация пути. Полная защита от path traversal требует
        # ограничения базовой директории (см. допущения в README)
        if not path.suffix == ".csv":
            raise HTTPException(status_code=400, detail="Ожидается CSV-файл")
        if not path.is_file():
            raise HTTPException(status_code=404, detail=f"Файл не найден: {csv_path}")
        content = await asyncio.to_thread(path.read_bytes)
    else:
        raise HTTPException(
            status_code=400,
            detail="Необходимо передать CSV-файл (file) или путь к CSV (csv_path)",
        )

    try:
        report = await service.build_report(content)
    except (ValueError, KeyError, UnicodeDecodeError, ParserError, EmptyDataError) as e:
        raise HTTPException(status_code=422, detail=f"Ошибка обработки CSV: {e}")

    return ReportResponse(
        by_status=report.by_status,
        by_warehouse=report.by_warehouse,
        top_skus=report.top_skus,
    )
