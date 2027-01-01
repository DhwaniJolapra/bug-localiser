import io
import zipfile

from buglocaliser.analysis import findings


def make_zip(**files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, text in files.items():
            archive.writestr(name.replace("__", "."), text)
    return data.getvalue()


def test_finds_secrets_without_showing_them():
    code = 'password = "hunter2hunter2"\nimport os\nos.system("ls " + name)\n'
    found = findings.all_findings(make_zip(app__py=code))

    assert {"Secrets", "Security"} <= {f["category"] for f in found}
    assert "hunter2" not in str(found)


def test_checks_only_exact_versions(monkeypatch):
    monkeypatch.setattr(findings, "ask_osv", lambda q: [{"vulns": [{"id": "TEST-1"}]}])

    result = findings.library_findings(make_zip(requirements__txt="flask==0.1\nrequests>=2\n"))

    assert result["checked"] == 1
    assert result["findings"][0]["message"] == "flask 0.1: TEST-1"
