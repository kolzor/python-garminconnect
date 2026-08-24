from types import SimpleNamespace
from unittest.mock import patch

import pytest

from garminconnect import client as client_mod
from garminconnect.client import (
    _emit_widget_shape_diagnostic,
    _WidgetShapeDiagnosticComplete,
)


def _response(text: str, status_code: int = 200) -> SimpleNamespace:
    return SimpleNamespace(
        text=text,
        status_code=status_code,
        url="https://sso.garmin.com/sso/signin",
    )


def _diagnostic(monkeypatch, capsys, response: SimpleNamespace) -> dict[str, str]:
    monkeypatch.setenv("GARMIN_WIDGET_SHAPE_DIAGNOSTIC", "1")
    _emit_widget_shape_diagnostic(response)
    return dict(line.split("=", 1) for line in capsys.readouterr().out.splitlines())


def test_title_only_page_fails_closed(monkeypatch, capsys):
    result = _diagnostic(
        monkeypatch,
        capsys,
        _response("<title>GARMIN Authentication Application</title>"),
    )
    assert result == {
        "widget_page_observed": "true",
        "widget_otp_input_present": "false",
        "widget_challenge_fields_present": "false",
        "widget_service_ticket_present": "false",
        "widget_shape_class": "unrecognized_challenge",
    }


def test_structured_mfa_page_is_classified_without_raw_output(monkeypatch, capsys):
    html = (
        "<title>GARMIN Authentication Application</title>"
        '<input id="mfa-code" type="text">'
        '<script>var customerGuid = "synthetic-guid"; '
        'var mfaMethod = "email";</script>'
    )
    result = _diagnostic(monkeypatch, capsys, _response(html))
    assert result["widget_shape_class"] == "structured_mfa"
    assert result["widget_otp_input_present"] == "true"
    assert result["widget_challenge_fields_present"] == "true"


def test_success_and_explicit_failures_use_precedence(monkeypatch, capsys):
    success = _diagnostic(
        monkeypatch,
        capsys,
        _response("<title>Success</title>?ticket=ST-synthetic"),
    )
    assert success["widget_shape_class"] == "success"
    rate_limited = _diagnostic(monkeypatch, capsys, _response("", status_code=429))
    assert rate_limited["widget_shape_class"] == "rate_limited"
    forbidden = _diagnostic(monkeypatch, capsys, _response("", status_code=403))
    assert forbidden["widget_shape_class"] == "forbidden"


def test_widget_path_stops_after_one_post_without_mfa_or_ticket_side_effects(
    monkeypatch, capsys
):
    class FakeSession:
        def __init__(self):
            self.post_urls: list[str] = []

        def get(self, _url, **_kwargs):
            response = _response('<input name="_csrf" value="synthetic-csrf">')
            response.ok = True
            return response

        def post(self, url, **_kwargs):
            self.post_urls.append(url)
            response = _response(
                "<title>GARMIN Authentication Application</title>"
                '<input id="mfa-code" type="text">'
                '<script>var customerGuid = "synthetic-guid"; '
                'var mfaMethod = "email";</script>'
            )
            response.ok = True
            return response

    session = FakeSession()
    monkeypatch.setenv("GARMIN_WIDGET_SHAPE_DIAGNOSTIC", "1")
    c = client_mod.Client()
    with (
        patch.object(client_mod, "HAS_CFFI", True),
        patch.object(
            client_mod, "cffi_requests", SimpleNamespace(Session=lambda **_: session)
        ),
        patch.object(client_mod.time, "sleep"),
        patch.object(c, "_establish_session") as establish,
        pytest.raises(_WidgetShapeDiagnosticComplete),
    ):
        c._widget_web_login("synthetic@example.test", "synthetic-password")

    assert len(session.post_urls) == 1
    assert "/sso/signin" in session.post_urls[0]
    assert not any("verifyMFA" in url for url in session.post_urls)
    establish.assert_not_called()
    assert capsys.readouterr().out.splitlines() == [
        "widget_page_observed=true",
        "widget_otp_input_present=true",
        "widget_challenge_fields_present=true",
        "widget_service_ticket_present=false",
        "widget_shape_class=structured_mfa",
    ]
