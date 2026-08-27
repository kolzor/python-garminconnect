import garminconnect
from garminconnect import client as client_mod


def test_post_ticket_diagnostic_tracks_latest_sanitized_record(monkeypatch, capsys):
    monkeypatch.setenv("LILVIC_POST_TICKET_DIAGNOSTIC", "1")
    client_mod._reset_post_ticket_diagnostic()

    client_mod._emit_post_ticket_diagnostic("di_exchange", "connection")
    client_mod._emit_post_ticket_diagnostic("jwt_fallback", "authentication")

    assert capsys.readouterr().out == ""
    assert client_mod.os.environ["LILVIC_POST_TICKET_DIAGNOSTIC_STAGE"] == "jwt_fallback"
    assert client_mod.os.environ["LILVIC_POST_TICKET_DIAGNOSTIC_OUTCOME"] == "authentication"


def test_post_ticket_diagnostic_disabled_by_default(monkeypatch, capsys):
    monkeypatch.delenv("LILVIC_POST_TICKET_DIAGNOSTIC", raising=False)
    client_mod._reset_post_ticket_diagnostic()

    client_mod._emit_post_ticket_diagnostic("wrapper_login", "connection")

    assert capsys.readouterr().out == ""


def test_garmin_login_production_path_emits_success(monkeypatch, capsys):
    monkeypatch.setenv("LILVIC_POST_TICKET_DIAGNOSTIC", "1")
    client_mod._reset_post_ticket_diagnostic()
    garmin = garminconnect.Garmin("synthetic@example.test", "synthetic-password")
    monkeypatch.setattr(
        garmin.client, "login", lambda *_args, **_kwargs: (None, None)
    )
    monkeypatch.setattr(garmin, "_load_profile_and_settings", lambda: None)

    assert garmin.login() == (None, None)
    assert capsys.readouterr().out == ""
    assert client_mod.os.environ["LILVIC_POST_TICKET_DIAGNOSTIC_STAGE"] == "wrapper_login"
    assert client_mod.os.environ["LILVIC_POST_TICKET_DIAGNOSTIC_OUTCOME"] == "success"
