from buglocaliser.analysis.report import api_reference, checklist, report

DNA = {"env_file": False, "test_files": 0, "readme": True, "dependencies": ["fastapi"]}
SECRET = {"category": "Secrets", "kind": "Password or key in code", "path": "a.py", "line": 1, "code": "hidden-value"}


def test_checklist_reflects_findings():
    assert [c["ok"] for c in checklist(DNA, [SECRET])] == [False, True, False, True, True]


def test_report_has_no_code():
    assert "hidden-value" not in report("shop", DNA, [SECRET])


def test_api_reference_uses_the_docstring():
    text = api_reference({"main.py": '@app.get("/items")\ndef items(limit):\n    """List items."""\n'})

    assert "## GET /items" in text and "List items." in text and "limit" in text
