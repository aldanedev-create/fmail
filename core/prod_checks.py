"""Fail-fast checks for production. Called before middleware registration."""


def validate_production_settings(settings) -> None:
    if getattr(settings, "DEBUG", True):
        return  # development / tests

    errors: list[str] = []

    if len(getattr(settings, "SECRET_KEY", "") or "") < 32:
        errors.append("FLAXON_SECRET_KEY must be at least 32 characters in production")

    db_url = getattr(settings, "DATABASE_URL", "") or ""
    if db_url.startswith("sqlite://") and not getattr(settings, "ALLOW_SQLITE_IN_PRODUCTION", False):
        errors.append(
            "SQLite in production requires ALLOW_SQLITE_IN_PRODUCTION=1 "
            "(single instance + persistent disk only)"
        )

    if not getattr(settings, "MAIL_HOST", "") and not getattr(settings, "MAIL_ALLOW_CONSOLE", False):
        errors.append("MAIL_HOST is required in production (or set MAIL_ALLOW_CONSOLE=1 for dev only)")

    if getattr(settings, "MAIL_USE_TLS", False) and getattr(settings, "MAIL_USE_SSL", False):
        errors.append("Set only one of MAIL_USE_TLS / MAIL_USE_SSL")

    if getattr(settings, "INBOUND_ENABLED", True) and not getattr(settings, "INBOUND_WEBHOOK_SECRET", ""):
        errors.append("INBOUND_WEBHOOK_SECRET is required when INBOUND_ENABLED=1")

    hosts = [
        h for h in (getattr(settings, "ALLOWED_HOSTS", []) or [])
        if h not in ("localhost", "127.0.0.1", "testserver")
    ]
    if not hosts:
        errors.append("FLAXON_ALLOWED_HOSTS must contain the public host in production")

    if errors:
        raise RuntimeError(
            "Production configuration is invalid:\n - " + "\n - ".join(errors)
        )
