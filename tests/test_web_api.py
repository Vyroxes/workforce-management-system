from app.web_api import DesktopApi


def test_bridge_checks_identity_and_hides_password_hash(system, monkeypatch):
    from app.security import remember_me
    monkeypatch.setattr(remember_me, "forget_session", lambda: None)
    api = DesktopApi()
    assert api.request("employees", [])["expired"]
    api._actor = system["admin"]
    result = api.request("employees", [])
    assert result["ok"] and result["data"]
    assert "password_hash" not in result["data"][0]["user"]
    api._actor = system["actors"][0]
    assert not api.request("employees", [])["ok"]
    assert api.request("employee_id", [])["data"] == system["employees"][0]
    assert api.request("profile", [])["ok"]
    assert api.request("tasks", [])["ok"]
    assert api.request("logout", [])["ok"]
    assert api.request("tasks", [])["expired"]
