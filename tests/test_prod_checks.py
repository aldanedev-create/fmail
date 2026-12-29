from types import SimpleNamespace

import pytest

from core.prod_checks import validate_production_settings


def make_settings(**overrides):
    base = dict(
        DEBUG=False,
        SECRET_KEY="x" * 40,
        DATABASE_URL="postgres://user:pass@host/db",
        MAIL_HOST="smtp.example.com",
        MAIL_USE_TLS=True,
        MAIL_USE_SSL=False,
        INBOUND_ENABLED=True,
        INBOUND_WEBHOOK_SECRET="strong-secret",
        ALLOWED_HOSTS=["fmail.example.com"],
        ALLOW_SQLITE_IN_PRODUCTION=False,
        MAIL_ALLOW_CONSOLE=False,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_valid_production_settings_pass():
    validate_production_settings(make_settings())


def test_dev_settings_skip_all_checks():
    validate_production_settings(SimpleNamespace(DEBUG=True))


@pytest.mark.parametrize("field,value", [
    ("SECRET_KEY", "short"),
    ("DATABASE_URL", "sqlite:///tmp/app.sqlite3"),
    ("MAIL_HOST", ""),
    ("INBOUND_WEBHOOK_SECRET", ""),
    ("ALLOWED_HOSTS", ["localhost", "127.0.0.1"]),
])
def test_bad_production_settings_rejected(field, value):
    with pytest.raises(RuntimeError):
        validate_production_settings(make_settings(**{field: value}))


def test_sqlite_allowed_with_explicit_flag():
    validate_production_settings(make_settings(
        DATABASE_URL="sqlite:///var/data/app.sqlite3",
        ALLOW_SQLITE_IN_PRODUCTION=True,
    ))


def test_tls_and_ssl_together_rejected():
    with pytest.raises(RuntimeError):
        validate_production_settings(make_settings(MAIL_USE_TLS=True, MAIL_USE_SSL=True))
