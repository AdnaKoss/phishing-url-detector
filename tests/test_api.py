import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_predict_rejects_blank_url(client):
    resp = client.post("/predict", json={"url": "   "})
    assert resp.status_code == 422


def test_predict_rejects_missing_url(client):
    resp = client.post("/predict", json={})
    assert resp.status_code == 422


def test_predict_returns_classification(client, monkeypatch):
    # Avoid a real network round-trip in CI: force offline feature extraction.
    from features.extractor import URLFeatureExtractor
    import api.main as main_module

    main_module._state["extractor"] = URLFeatureExtractor(timeout=3.0, fetch_remote=False)

    resp = client.post("/predict", json={"url": "http://example.com"})
    assert resp.status_code == 200
    body = resp.json()

    assert body["classification"] in ("phishing", "legitimate")
    assert 0.0 <= body["confidence"] <= 1.0
    assert abs(body["phishing_probability"] + body["legitimate_probability"] - 1.0) < 1e-6
    assert len(body["top_features"]) == 8
    for feat in body["top_features"]:
        assert feat["feature"]
        assert feat["value"] in (-1, 0, 1)
        assert isinstance(feat["approximated"], bool)


def test_predict_adds_scheme_when_missing(client, monkeypatch):
    from features.extractor import URLFeatureExtractor
    import api.main as main_module

    main_module._state["extractor"] = URLFeatureExtractor(timeout=3.0, fetch_remote=False)

    resp = client.post("/predict", json={"url": "example.com"})
    assert resp.status_code == 200
    assert resp.json()["url"].startswith("http://")
