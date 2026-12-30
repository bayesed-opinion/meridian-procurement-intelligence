"""Integration tests for Ghost PO API endpoints (T-202 / T-204)."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_get_watchlist(auth_headers, seeded):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=auth_headers) as client:
        resp = await client.get("/api/v1/ghostpo/watchlist")
        assert resp.status_code == 200
        data = resp.json()
        assert "watchlist" in data
        assert isinstance(data["watchlist"], list)
        if len(data["watchlist"]) > 0:
            item = data["watchlist"][0]
            assert "po_id" in item
            assert "risk_score" in item
            assert "vendor_name" in item
            assert "driving_signals" in item


@pytest.mark.asyncio
async def test_analyze_ghostpo(auth_headers, seeded):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=auth_headers) as client:
        resp = await client.post("/api/v1/ghostpo/analyze", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert "watchlist" in data
        assert "computed_at" in data
        assert len(data["watchlist"]) > 0


@pytest.mark.asyncio
async def test_get_invoices(auth_headers, seeded):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=auth_headers) as client:
        resp = await client.get("/api/v1/ghostpo/invoices")
        assert resp.status_code == 200
        invoices = resp.json()
        assert isinstance(invoices, list)
        if len(invoices) > 0:
            inv = invoices[0]
            assert "invoice_id" in inv
            assert "po_id" in inv
            assert "amount" in inv
            assert "reconciled" in inv


@pytest.mark.asyncio
async def test_get_invoices_direct_route(auth_headers, seeded):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=auth_headers) as client:
        resp = await client.get("/api/v1/invoices")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

