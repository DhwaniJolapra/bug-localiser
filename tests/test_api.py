from fastapi.testclient import TestClient

from buglocaliser.api import app as api

client = TestClient(api.app)
GOOD = {"repo": "a/b", "commit": "0" * 40, "report": "the form crashes on save"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_rejects_bad_commit():
    assert client.post("/localise", json={**GOOD, "commit": "--force"}).status_code == 422


def test_unknown_project(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "REPOS", tmp_path)

    assert client.post("/localise", json=GOOD).status_code == 404


def test_returns_results(tmp_path, monkeypatch):
    (tmp_path / "a__b").mkdir()
    monkeypatch.setattr(api, "REPOS", tmp_path)
    monkeypatch.setattr(api.service, "localise", lambda *args: [{"function": "save"}])

    assert client.post("/localise", json=GOOD).json() == {"results": [{"function": "save"}]}
