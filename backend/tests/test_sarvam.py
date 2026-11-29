import hashlib
import hmac
import time

from app.routers.sarvam import _verify_sarvam_signature


def test_sarvam_signature_accepts_valid_recent_payload():
    secret = "whsec_test_secret"
    timestamp = str(int(time.time()))
    body = b'{"interaction_id":"call-1"}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()

    assert _verify_sarvam_signature(secret, timestamp, body, f"sha256={digest}")


def test_sarvam_signature_rejects_modified_body():
    secret = "whsec_test_secret"
    timestamp = str(int(time.time()))
    body = b'{"interaction_id":"call-1"}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()

    assert not _verify_sarvam_signature(
        secret, timestamp, body + b" ", f"sha256={digest}"
    )


def test_sarvam_signature_rejects_stale_timestamp():
    secret = "whsec_test_secret"
    timestamp = str(int(time.time()) - 600)
    body = b'{"interaction_id":"call-1"}'
    digest = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()

    assert not _verify_sarvam_signature(secret, timestamp, body, f"sha256={digest}")
