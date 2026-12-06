import pytest

from app.core.passwords import WeakPasswordError, hash_password, validate_policy, verify_password

GOOD = "violet-giraffe-tractor-lantern-42"


def test_hash_and_verify():
    hashed = hash_password(GOOD)
    assert hashed.startswith("$argon2id$")
    assert verify_password(GOOD, hashed)
    assert not verify_password("wrong-password-123", hashed)


def test_verify_garbage_hash_is_false():
    assert verify_password(GOOD, "not-a-hash") is False


def test_too_short_rejected():
    with pytest.raises(WeakPasswordError, match="at least"):
        validate_policy("Ab1!xyz")


def test_weak_password_rejected():
    with pytest.raises(WeakPasswordError, match="too weak"):
        validate_policy("password1234")


def test_password_based_on_email_rejected():
    with pytest.raises(WeakPasswordError):
        validate_policy("alice-wonderland1", ["alice-wonderland1@example.org"])


def test_strong_password_accepted():
    validate_policy(GOOD, ["user@example.org"])
