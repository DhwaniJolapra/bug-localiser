from buglocaliser.analysis.checkup import checkup
from buglocaliser.web.server import investigate

APP = '''@app.post("/upload")
def upload(items=[]):
    try:
        save(items)
    except:
        pass


@app.get("/docs")
def documents():
    return load()
'''


def test_finds_problems_without_a_report():
    kinds = [(f["kind"], f["line"]) for f in checkup({"main.py": APP})]

    assert ("Endpoint without error handling", 10) in kinds
    assert ("Possible mistake", 5) in kinds


def test_unrelated_report_finds_nothing():
    report = "Login is not working when the email is wrong, it should show an error"

    assert investigate({"main.py": APP}, report)["suspects"] == []
