"""API-тесты: stocks."""



class TestStocksAPI:
    async def _create_product_and_warehouse(self, client):
        p = await client.post("/products", json={"sku": "SKU-T", "name": "Test"})
        w = await client.post("/warehouses", json={"name": "Warehouse"})
        return p.json()["id"], w.json()["id"]

    async def test_inbound(self, client):
        pid, wid = await self._create_product_and_warehouse(client)
        resp = await client.post(
            "/stocks/inbound",
            json={"product_id": pid, "warehouse_id": wid, "qty": 100},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["available_qty"] == 100
        assert data["reserved_qty"] == 0

    async def test_inbound_negative_qty_rejected(self, client):
        pid, wid = await self._create_product_and_warehouse(client)
        resp = await client.post(
            "/stocks/inbound",
            json={"product_id": pid, "warehouse_id": wid, "qty": -5},
        )
        assert resp.status_code == 422

    async def test_get_stocks_empty(self, client):
        resp = await client.get("/stocks")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_get_stocks_filter_by_sku(self, client):
        """Задание требует: GET /stocks с фильтрами по sku, warehouse_id."""
        # Создаём 2 товара, 1 склад, 2 остатка
        p1 = await client.post("/products", json={"sku": "FILTER-A", "name": "A"})
        p2 = await client.post("/products", json={"sku": "FILTER-B", "name": "B"})
        w = await client.post("/warehouses", json={"name": "W"})
        pid1, pid2, wid = p1.json()["id"], p2.json()["id"], w.json()["id"]

        await client.post("/stocks/inbound", json={"product_id": pid1, "warehouse_id": wid, "qty": 10})
        await client.post("/stocks/inbound", json={"product_id": pid2, "warehouse_id": wid, "qty": 20})

        # Все
        resp = await client.get("/stocks")
        assert len(resp.json()) == 2

        # По SKU
        resp = await client.get("/stocks", params={"sku": "FILTER-A"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["available_qty"] == 10

    async def test_get_stocks_filter_by_warehouse(self, client):
        p = await client.post("/products", json={"sku": "FILTER-WH", "name": "T"})
        w1 = await client.post("/warehouses", json={"name": "WH-1"})
        w2 = await client.post("/warehouses", json={"name": "WH-2"})
        pid, wid1, wid2 = p.json()["id"], w1.json()["id"], w2.json()["id"]

        await client.post("/stocks/inbound", json={"product_id": pid, "warehouse_id": wid1, "qty": 10})
        await client.post("/stocks/inbound", json={"product_id": pid, "warehouse_id": wid2, "qty": 20})

        resp = await client.get("/stocks", params={"warehouse_id": wid1})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["available_qty"] == 10
