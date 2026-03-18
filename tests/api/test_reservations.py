"""API-тесты: reservations — happy path и негативные кейсы."""

from uuid import uuid4


class TestReservationsAPI:
    async def _setup(self, client, available_qty: int = 100):
        """Создаёт продукт, склад, пополняет остаток."""
        p = await client.post("/products", json={"sku": f"S-{uuid4().hex[:6]}", "name": "T"})
        w = await client.post("/warehouses", json={"name": "W"})
        pid, wid = p.json()["id"], w.json()["id"]
        await client.post(
            "/stocks/inbound",
            json={"product_id": pid, "warehouse_id": wid, "qty": available_qty},
        )
        return pid, wid

    # ── Happy path ──────────────────────────────────────────

    async def test_create_reservation(self, client):
        pid, wid = await self._setup(client, 100)
        resp = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "NEW"
        assert data["qty"] == 10

    async def test_confirm_reservation(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        resp = await client.post(f"/reservations/{rid}/confirm")
        assert resp.status_code == 200
        assert resp.json()["status"] == "CONFIRMED"

    async def test_cancel_reservation(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        resp = await client.post(f"/reservations/{rid}/cancel")
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    async def test_get_reservation(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        resp = await client.get(f"/reservations/{rid}")
        assert resp.status_code == 200
        assert resp.json()["id"] == rid

    # ── Идемпотентность ─────────────────────────────────────

    async def test_confirm_twice_is_idempotent(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        await client.post(f"/reservations/{rid}/confirm")
        resp = await client.post(f"/reservations/{rid}/confirm")
        assert resp.status_code == 200
        assert resp.json()["status"] == "CONFIRMED"

    async def test_cancel_twice_is_idempotent(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        await client.post(f"/reservations/{rid}/cancel")
        resp = await client.post(f"/reservations/{rid}/cancel")
        assert resp.status_code == 200
        assert resp.json()["status"] == "CANCELLED"

    # ── Негативные кейсы ────────────────────────────────────

    async def test_insufficient_stock_returns_409(self, client):
        pid, wid = await self._setup(client, 5)
        resp = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        assert resp.status_code == 409

    async def test_stock_not_found_returns_404(self, client):
        resp = await client.post(
            "/reservations",
            json={"product_id": str(uuid4()), "warehouse_id": str(uuid4()), "qty": 1},
        )
        assert resp.status_code == 404

    async def test_reservation_not_found_returns_404(self, client):
        resp = await client.post(f"/reservations/{uuid4()}/confirm")
        assert resp.status_code == 404

    async def test_get_nonexistent_reservation_returns_404(self, client):
        resp = await client.get(f"/reservations/{uuid4()}")
        assert resp.status_code == 404

    async def test_confirm_cancelled_returns_409(self, client):
        pid, wid = await self._setup(client, 100)
        create = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": 10},
        )
        rid = create.json()["id"]
        await client.post(f"/reservations/{rid}/cancel")
        resp = await client.post(f"/reservations/{rid}/confirm")
        assert resp.status_code == 409

    async def test_negative_qty_returns_422(self, client):
        pid, wid = await self._setup(client, 100)
        resp = await client.post(
            "/reservations",
            json={"product_id": pid, "warehouse_id": wid, "qty": -5},
        )
        assert resp.status_code == 422
