import io
import zipfile

from fastapi.testclient import TestClient

from buglocaliser.web import server, store


def test_project_and_investigation_are_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "t.db")
    client = TestClient(server.app)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("cart.py", "def total(items):\n    return sum(items)\n")

    pid = client.post("/api/v1/projects?name=shop", content=data.getvalue()).json()["id"]
    client.post(f"/api/v1/projects/{pid}/investigations", json={"report": "total fails on None"})
    saved = client.get("/api/v1/summary").json()

    assert saved["investigations"][0]["suspects"][0]["name"] == "total"
    client.delete(f"/api/v1/projects/{pid}")
    assert client.get("/api/v1/summary").json()["investigations"] == []


def test_files_never_include_env(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "t.db")
    client = TestClient(server.app)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("a.py", "x = 1\n")
        archive.writestr(".env", "KEY=secret")

    pid = client.post("/api/v1/projects?name=p", content=data.getvalue()).json()["id"]

    assert client.get(f"/api/v1/projects/{pid}/files").json() == {"a.py": "x = 1\n"}
