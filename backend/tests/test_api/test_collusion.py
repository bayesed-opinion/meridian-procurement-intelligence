"""T-305: POST /api/v1/collusion/analyze -- endpoint-level test (not just the engine).

Path updated 2026-07-28 post-merge with upstream/dev: the app now mounts every
router under /api/v1/* (app/main.py), where it used to be mounted at the bare
/collusion prefix the router declared itself.
"""


def test_analyze_returns_200(client):
    resp = client.post("/api/v1/collusion/analyze", json={})
    assert resp.status_code == 200


def test_analyze_response_shape(client):
    resp = client.post("/api/v1/collusion/analyze", json={})
    body = resp.json()
    assert len(body["clusters"]) == 2
    assert len(body["graph_edges"]) > 0


def test_analyze_accepts_optional_tender_id(client):
    resp = client.post("/api/v1/collusion/analyze", json={"tender_id": "any-value"})
    assert resp.status_code == 200
