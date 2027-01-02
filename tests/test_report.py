from buglocaliser.analysis.plan import prioritise, verdict
from buglocaliser.analysis.report import api_reference, checklist, report

DNA = {"env_file": False, "test_files": 0, "readme": True, "dependencies": ["fastapi"]}
SECRET = {"category": "Secrets", "kind": "Password or key in code", "path": "a.py", "line": 1, "code": "hidden-value"}


def test_checklist_reflects_findings():
    assert [c["ok"] for c in checklist(DNA, [SECRET])] == [False, True, False, True, True]


def test_plan_puts_secrets_first_and_leaves_out_code():
    files = {"a.py": 'key = "x"\n\ndef load():\n    pass\n\ndef run():\n    load()\n'}
    quality = {"category": "Quality", "kind": "Hard to change safely", "path": "a.py", "line": 3, "code": ""}

    plan = prioritise([quality, SECRET], files)
    text = report("shop", verdict(plan), plan, [], [])

    assert [f["category"] for f in plan] == ["Secrets", "Quality"]
    assert plan[1]["used_by"] == 1
    assert verdict(plan)["level"] == "stop"
    assert "hidden-value" not in text


def test_api_reference_uses_the_docstring():
    text = api_reference({"main.py": '@app.get("/items")\ndef items(limit):\n    """List items."""\n'})

    assert "## GET /items" in text and "List items." in text and "limit" in text
