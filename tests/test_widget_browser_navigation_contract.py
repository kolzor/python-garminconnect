"""Synthetic request-contract tests for the widget login production path."""

from types import SimpleNamespace

import garminconnect.client as client_module


class _Response:
    status_code = 200
    ok = True
    url = "https://sso.synthetic.test/sso/signin"
    text = '<input name="_csrf" value="csrf">'


class _Session:
    def __init__(self) -> None:
        self.init_kwargs: dict[str, object] = {}
        self.post_kwargs: dict[str, object] = {}

    def get(self, *args: object, **kwargs: object) -> _Response:
        return _Response()

    def post(self, *args: object, **kwargs: object) -> SimpleNamespace:
        self.post_kwargs = kwargs
        return SimpleNamespace(
            status_code=200,
            ok=True,
            url="https://sso.synthetic.test/sso/signin",
            text='<a href="?ticket=ST-synthetic"></a>',
        )


def _run_widget_login(monkeypatch) -> dict[str, object]:
    session = _Session()

    def session_factory(**kwargs: object) -> _Session:
        session.init_kwargs = kwargs
        return session

    monkeypatch.setattr(client_module.cffi_requests, "Session", session_factory)
    monkeypatch.setattr(client_module.time, "sleep", lambda _seconds: None)
    client = client_module.Client()
    monkeypatch.setattr(client, "_establish_session", lambda *_args, **_kwargs: None)
    client._widget_web_login("synthetic@example.test", "synthetic-password")
    assert session.init_kwargs == {"impersonate": "chrome", "timeout": 30}
    return session.post_kwargs


def _shape(kwargs: dict[str, object]) -> dict[str, object]:
    headers = kwargs["headers"]
    assert isinstance(headers, dict)
    return {
        "origin": headers.get("Origin"),
        "referer": headers.get("Referer"),
        "sec_fetch_site": headers.get("Sec-Fetch-Site"),
        "sec_fetch_mode": headers.get("Sec-Fetch-Mode"),
        "sec_fetch_user": headers.get("Sec-Fetch-User"),
        "sec_fetch_dest": headers.get("Sec-Fetch-Dest"),
    }


def test_widget_post_uses_browser_navigation_contract(monkeypatch) -> None:
    assert _shape(_run_widget_login(monkeypatch)) == {
        "origin": "https://sso.garmin.com",
        "referer": "https://sso.synthetic.test/sso/signin",
        "sec_fetch_site": "same-origin",
        "sec_fetch_mode": "navigate",
        "sec_fetch_user": "?1",
        "sec_fetch_dest": "document",
    }
