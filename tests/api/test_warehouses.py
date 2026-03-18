"""API-тесты: warehouses."""



class TestWarehousesAPI:
    async def test_create_warehouse(self, client):
        resp = await client.post("/warehouses", json={"name": "Склад Москва"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Склад Москва"
        assert "id" in data

    async def test_create_warehouse_empty_name_rejected(self, client):
        resp = await client.post("/warehouses", json={"name": ""})
        assert resp.status_code == 422

    async def test_create_warehouse_no_body_rejected(self, client):
        resp = await client.post("/warehouses", json={})
        assert resp.status_code == 422
