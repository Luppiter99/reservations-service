"""API-тесты: reports — загрузка CSV и pandas-отчёт."""

import tempfile
from pathlib import Path



SAMPLE_CSV = (
    b"sku,warehouse_id,qty,status\n"
    b"SKU-1,WH-1,10,NEW\n"
    b"SKU-1,WH-1,5,CONFIRMED\n"
    b"SKU-2,WH-2,20,NEW\n"
    b"SKU-2,WH-1,3,CANCELLED\n"
    b"SKU-1,WH-2,7,NEW\n"
)


class TestReportsAPI:
    async def test_report_happy_path(self, client):
        resp = await client.post(
            "/reports/reservations",
            files={"file": ("report.csv", SAMPLE_CSV, "text/csv")},
        )
        assert resp.status_code == 200
        data = resp.json()

        assert data["by_status"]["NEW"] == 3
        assert data["by_status"]["CONFIRMED"] == 1
        assert data["by_status"]["CANCELLED"] == 1

        assert data["by_warehouse"]["WH-1"] == 18
        assert data["by_warehouse"]["WH-2"] == 27

        assert len(data["top_skus"]) == 2
        assert data["top_skus"][0]["sku"] == "SKU-2"
        assert data["top_skus"][0]["qty"] == 23

    async def test_report_via_csv_path(self, client):
        """Задание: 'принять CSV-файл или путь к CSV'."""
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            f.write(SAMPLE_CSV)
            csv_path = f.name

        resp = await client.post(
            "/reports/reservations",
            data={"csv_path": csv_path},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["by_status"]["NEW"] == 3

        Path(csv_path).unlink(missing_ok=True)

    async def test_report_csv_path_not_found(self, client):
        resp = await client.post(
            "/reports/reservations",
            data={"csv_path": "/nonexistent/file.csv"},
        )
        assert resp.status_code == 404

    async def test_report_no_input_returns_400(self, client):
        resp = await client.post("/reports/reservations", data={})
        assert resp.status_code == 400

    async def test_report_non_csv_rejected(self, client):
        resp = await client.post(
            "/reports/reservations",
            files={"file": ("report.txt", b"hello", "text/plain")},
        )
        assert resp.status_code == 400
        assert "CSV" in resp.json()["detail"]

    async def test_report_malformed_csv(self, client):
        bad_csv = b"wrong,columns\n1,2\n"
        resp = await client.post(
            "/reports/reservations",
            files={"file": ("report.csv", bad_csv, "text/csv")},
        )
        assert resp.status_code == 422

    async def test_report_empty_csv(self, client):
        empty_csv = b"sku,warehouse_id,qty,status\n"
        resp = await client.post(
            "/reports/reservations",
            files={"file": ("report.csv", empty_csv, "text/csv")},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["by_status"] == {}
        assert data["by_warehouse"] == {}
        assert data["top_skus"] == []
