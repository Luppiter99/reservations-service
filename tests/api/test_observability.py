"""API-тесты: observability — /health, /metrics."""



class TestObservabilityAPI:
    async def test_health_returns_ok(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_metrics_returns_prometheus_format(self, client):
        resp = await client.get("/metrics")
        assert resp.status_code == 200
        # Prometheus text format содержит HELP и TYPE
        text = resp.text
        assert "http_requests_total" in text or "# HELP" in text
