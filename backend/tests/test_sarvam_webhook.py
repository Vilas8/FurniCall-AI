import hashlib
import hmac
import time

from app.routers.sarvam_webhook import _transcript_text, _verify_signature


def test_verify_valid_sarvam_signature():
    secret = "whsec_test-secret"
    timestamp = str(int(time.time()))
    body = b'{"interaction_id":"call-1"}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()

    assert _verify_signature(secret, timestamp, body, f"sha256={digest}")


def test_reject_tampered_sarvam_body():
    secret = "whsec_test-secret"
    timestamp = str(int(time.time()))
    original = b'{"interaction_id":"call-1"}'
    changed = b'{"interaction_id":"call-2"}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + original,
        hashlib.sha256,
    ).hexdigest()

    assert not _verify_signature(secret, timestamp, changed, f"sha256={digest}")


def test_reject_expired_sarvam_signature():
    secret = "whsec_test-secret"
    timestamp = str(int(time.time()) - 600)
    body = b'{}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()

    assert not _verify_signature(secret, timestamp, body, f"sha256={digest}")


def test_transcript_supports_english_and_indic_text():
    transcript = _transcript_text([
        {"role": "user", "en_text": "I need a sofa", "indic_text": "ನನಗೆ ಸೋಫಾ ಬೇಕು"},
        {"role": "agent", "en_text": "What is your budget?"},
    ])

    assert "User: I need a sofa / ನನಗೆ ಸೋಫಾ ಬೇಕು" in transcript
    assert "Agent: What is your budget?" in transcript
