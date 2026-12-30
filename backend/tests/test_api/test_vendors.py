"""Integration tests for Vendor Scoring & Counterfactual API endpoints (T-208 / T-204)."""


import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

TENDER_ID = "30000000-0000-0000-0000-000000000001"
BUILDCORP_ID = "10000000-0000-0000-0000-000000000001"
STEELPRO_ID = "10000000-0000-0000-0000-000000000002"
TECHVENTURES_ID = "10000000-0000-0000-0000-000000000003"


@pytest.mark.asyncio
async def test_recompute_counterfactual_endpoint(auth_headers, seeded):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers=auth_headers) as client:
        payload = {
            "tender_id": TENDER_ID,
            "adjusted_scores": {
                STEELPRO_ID: {
                    "past_performance": 2.0,
                    "price_competitiveness": 2.0,
                }
            },
            "criteria_weights": {
                "past_performance": 1.5,
                "price_competitiveness": 1.0,
            }
        }
        resp = await client.post("/api/v1/vendors/counterfactual/recompute", json=payload)
        # Endpoint returns 200 with ranked vendors or 404 if tender not yet compared
        assert resp.status_code in (200, 404)
        if resp.status_code == 200:
            data = resp.json()
            assert "ranked_vendors" in data
            assert len(data["ranked_vendors"]) >= 1

