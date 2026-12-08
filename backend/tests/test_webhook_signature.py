import hashlib
import hmac

from api import webhooks


def sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_valid_signature_accepted(monkeypatch):
    monkeypatch.setattr(webhooks, "WEBHOOK_SECRET", "s3cret")
    assert webhooks.verify_signature(b'{"a":1}', sign(b'{"a":1}', "s3cret"))


def test_wrong_missing_or_unconfigured_signature_rejected(monkeypatch):
    monkeypatch.setattr(webhooks, "WEBHOOK_SECRET", "s3cret")
    assert not webhooks.verify_signature(b"{}", sign(b"{}", "other"))
    assert not webhooks.verify_signature(b"{}", None)
    assert not webhooks.verify_signature(b"{}", "sha1=abc")
    monkeypatch.setattr(webhooks, "WEBHOOK_SECRET", None)
    assert not webhooks.verify_signature(b"{}", sign(b"{}", ""))


def test_repo_name_pattern():
    c, u = "123e4567-e89b-12d3-a456-426614174000", "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    assert webhooks.REPO_NAME_PATTERN.search(f"owner/dojo-{c}-{u}").groups() == (c, u)
    assert webhooks.REPO_NAME_PATTERN.search("owner/some-other-repo") is None
