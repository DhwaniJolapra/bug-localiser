import io
import zipfile

from buglocaliser.analysis.dna import project_dna, suggestions


def test_describes_a_project_without_reading_secrets():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("app/main.py", '@app.post("/upload")\ndef up():\n    os.getenv("API_KEY")\n')
        archive.writestr("requirements.txt", "fastapi>=0.1\nuvicorn\n")
        archive.writestr(".env", "API_KEY=do-not-show")

    dna = project_dna(data.getvalue())

    assert dna["frameworks"] == ["FastAPI"]
    assert dna["endpoints"] == [{"method": "POST", "route": "/upload", "path": "app/main.py", "line": 1}]
    assert dna["env"] == ["API_KEY"]
    assert "do-not-show" not in str(dna)
    assert {s["id"] for s in suggestions(dna)} == {"env", "api", "tests", "readme"}
