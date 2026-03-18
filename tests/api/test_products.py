"""API-тесты: products."""



class TestProductsAPI:
    async def test_create_product(self, client):
        resp = await client.post("/products", json={"sku": "SKU-001", "name": "Гвозди"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["sku"] == "SKU-001"
        assert data["name"] == "Гвозди"
        assert "id" in data

    async def test_create_product_validation_error(self, client):
        resp = await client.post("/products", json={"sku": "", "name": ""})
        assert resp.status_code == 422

    async def test_create_product_duplicate_sku_returns_409(self, client):
        await client.post("/products", json={"sku": "DUP-001", "name": "First"})
        resp = await client.post("/products", json={"sku": "DUP-001", "name": "Second"})
        assert resp.status_code == 409
        assert "DUP-001" in resp.json()["detail"]

    async def test_create_product_whitespace_sku_rejected(self, client):
        resp = await client.post("/products", json={"sku": "   ", "name": "Test"})
        assert resp.status_code == 422

    async def test_create_product_whitespace_name_rejected(self, client):
        resp = await client.post("/products", json={"sku": "SKU-WS", "name": "   "})
        assert resp.status_code == 422
