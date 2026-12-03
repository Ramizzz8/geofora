import pytest
from fastapi import HTTPException

from app.auth import LoginLimiter, check_new_credentials, hash_password, verify_password


def test_password_hash_is_salted_and_verifiable():
    a, b = hash_password("secreto123"), hash_password("secreto123")
    assert a != b and a.startswith("scrypt$") and "secreto123" not in a
    assert verify_password("secreto123", a)
    assert not verify_password("otra-cosa", a)
    assert not verify_password("secreto123", "basura")


def test_new_credentials_are_validated():
    assert check_new_credentials("  Ana@Ejemplo.COM ", "12345678") == "ana@ejemplo.com"
    for email, password in (("sin-arroba", "12345678"), ("a@b.c", "12345678"), ("ana@ejemplo.com", "corta")):
        with pytest.raises(HTTPException) as e:
            check_new_credentials(email, password)
        assert e.value.status_code == 422


def test_login_limiter_blocks_after_failures_and_forgets_after_the_window():
    t = [0.0]
    limiter = LoginLimiter(per_email=3, per_ip=5, window_s=60, now=lambda: t[0])
    for _ in range(3):
        limiter.check("a@x.com", "1.1.1.1")
        limiter.fail("a@x.com", "1.1.1.1")
    with pytest.raises(HTTPException) as e:
        limiter.check("a@x.com", "1.1.1.1")
    assert e.value.status_code == 429
    limiter.check("b@x.com", "2.2.2.2")  # otro correo y otra IP, sin bloqueo
    t[0] = 61
    limiter.check("a@x.com", "1.1.1.1")


def test_login_limiter_also_counts_by_ip():
    limiter = LoginLimiter(per_email=10, per_ip=2, window_s=60, now=lambda: 0)
    limiter.fail("a@x.com", "9.9.9.9")
    limiter.fail("b@x.com", "9.9.9.9")
    with pytest.raises(HTTPException):
        limiter.check("c@x.com", "9.9.9.9")
