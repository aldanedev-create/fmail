"""The public demo account and its restrictions."""

DEMO_DOMAIN = "@fmail.local"


def is_demo_email(email: str) -> bool:
    return email.lower().endswith(DEMO_DOMAIN)
