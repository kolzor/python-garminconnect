import garminconnect
from garminconnect import client as client_mod


def test_post_ticket_diagnostic_emits_only_first_sanitized_record(monkeypatch, capsys):
    monkeypatch.setenv("LILVIC_POST_TICKET_DIAGNOSTIC", "1")
    monkeypatch.delenv("LILVIC_POST_TICKET_DIAGNOSTIC_EMITTED", raising=False)

    client_mod._emit_post_ticket_diagnostic("di_exchange", "connection")
    client_mod._emit_post_ticket_diagnostic("jwt_fallback", "authentication")

    assert capsys.readouterr().out.splitlines() == [
        "post_ticket_stage=di_exchange",
        "post_ticket_outcome=connection",
    ]


def test_post_ticket_diagnostic_disabled_by_default(monkeypatch, capsys):
    monkeypatch.delenv("LILVIC_POST_TICKET_DIAGNOSTIC", raising=False)

    client_mod._emit_post_ticket_diagnostic("wrapper_login", "connection")

    assert capsys.readouterr().out == ""


def test_garmin_login_production_path_emits_success(monkeypatch, capsys):
    monkeypatch.setenv("LILVIC_POST_TICKET_DIAGNOSTIC", "1")
    monkeypatch.delenv("LILVIC_POST_TICKET_DIAGNOSTIC_EMITTED", raising=False)
    garmin = garminconnect.Garmin("synthetic@example.test", "synthetic-password")
    monkeypatch.setattr(
        garmin.client, "login", lambda *_args, **_kwargs: (None, None)
    )
    monkeypatch.setattr(garmin, "_load_profile_and_settings", lambda: None)

    assert garmin.login() == (None, None)
    assert capsys.readouterr().out.splitlines() == [
        "post_ticket_stage=wrapper_login",
        "post_ticket_outcome=success",
    ]
