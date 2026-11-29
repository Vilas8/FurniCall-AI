from app.telephony.exotel import readiness


def test_telephony_is_not_ready_without_credentials(monkeypatch):
    for key in (
        "EXOTEL_ACCOUNT_SID", "EXOTEL_API_KEY", "EXOTEL_API_TOKEN",
        "EXOTEL_CALLER_ID", "EXOTEL_STREAM_URL",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("EXOTEL_MEDIA_READY", "false")

    status = readiness()

    assert status["provider"] == "exotel"
    assert status["credentials_configured"] is False
    assert status["media_bridge_configured"] is False
    assert status["outbound_ready"] is False


def test_telephony_requires_media_ready_flag(monkeypatch):
    monkeypatch.setenv("EXOTEL_ACCOUNT_SID", "AC_TEST")
    monkeypatch.setenv("EXOTEL_API_KEY", "test-key")
    monkeypatch.setenv("EXOTEL_API_TOKEN", "test-token")
    monkeypatch.setenv("EXOTEL_CALLER_ID", "08000000000")
    monkeypatch.setenv("EXOTEL_STREAM_URL", "wss://example.invalid/media")
    monkeypatch.setenv("EXOTEL_MEDIA_READY", "false")

    status = readiness()

    assert status["credentials_configured"] is True
    assert status["media_bridge_configured"] is True
    assert status["outbound_ready"] is False
