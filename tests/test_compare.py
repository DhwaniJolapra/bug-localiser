import io
import zipfile

from fastapi.testclient import TestClient

from buglocaliser.web import server, store


def make_zip(code):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("a.py", code)
    return data.getvalue()


def test_new_version_shows_what_changed(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "t.db")
    client = TestClient(server.app)
    old = 'password = "hunter2hunter2"\n\ndef f(x=[]):\n    return x\n'
    new = '\n\ndef f(x=[]):\n    return x\n\ndef g(y={}):\n    return y\n'
    pid = client.post("/api/v1/projects?name=p", content=make_zip(old)).json()["id"]

    client.post(f"/api/v1/projects/{pid}/version", content=make_zip(new))
    result = client.get(f"/api/v1/projects/{pid}/compare").json()

    assert [f["category"] for f in result["fixed"]] == ["Secrets"]
    assert len(result["remaining"]) == 1
    assert len(result["new"]) == 1
