from buglocaliser.analysis import assistant

FILES = {"auth.py": 'def check_login(email):\n    key = "topsecretvalue"\n    return email\n'}


def test_sends_relevant_code_without_secrets(monkeypatch):
    seen = []
    monkeypatch.setattr(assistant, "chat", lambda m: seen.append(m) or "ok")

    result = assistant.ask(FILES, {}, "how does login check the email", [])

    assert result["sources"] == [{"path": "auth.py", "line": 1}]
    assert "topsecretvalue" not in str(seen)


def test_explains_when_model_is_off(monkeypatch):
    def offline(messages):
        raise OSError

    monkeypatch.setattr(assistant, "chat", offline)

    assert "not running" in assistant.ask(FILES, {}, "login email", [])["answer"]
