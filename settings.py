from pathlib import Path

from flaxon.config import env

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR
env.load(BASE_DIR / ".env")

ENVIRONMENT = env.str("FLAXON_ENV", default="development")
IS_PRODUCTION = ENVIRONMENT == "production"
PROJECT_NAME = "mail"
DEBUG = env.bool("FLAXON_DEBUG", default=False)
SECRET_KEY = env.str("FLAXON_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("FLAXON_SECRET_KEY is not set. See the Quick start in README.md.")
ALLOWED_HOSTS = env.list("FLAXON_ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "testserver"])
DATABASE_URL = env.str("DATABASE_URL", default=f"sqlite://{BASE_DIR / 'data' / 'app.sqlite3'}")
TIME_ZONE = "UTC"
ADMIN_ENABLED = False
CMS_ENABLED = False
ADMIN_STORE_BACKEND = "sqlite"

# --- Mail (Stage 4) ---
# Flaxon's env has only str/bool/list — parse integers explicitly.
MAIL_HOST = env.str("MAIL_HOST", default="")
MAIL_PORT = int(env.str("MAIL_PORT", default="587"))
MAIL_USERNAME = env.str("MAIL_USERNAME", default="")
MAIL_PASSWORD = env.str("MAIL_PASSWORD", default="")
MAIL_USE_TLS = env.bool("MAIL_USE_TLS", default=True)
MAIL_USE_SSL = env.bool("MAIL_USE_SSL", default=False)
MAIL_FROM = env.str("MAIL_FROM", default="noreply@fmail.local")

# No default — the webhook is disabled (503) until this is set.
INBOUND_WEBHOOK_SECRET = env.str("INBOUND_WEBHOOK_SECRET", default="")

ATTACHMENTS_DIR = env.str("ATTACHMENTS_DIR", default=str(BASE_DIR / "data" / "attachments"))

# Extra origins allowed to open WebSockets (same-origin is always allowed).
WS_ALLOWED_ORIGINS = env.list("WS_ALLOWED_ORIGINS", default=[])

# --- Production flags (see core/prod_checks.py) ---
INBOUND_ENABLED = env.bool("INBOUND_ENABLED", default=True)
ALLOW_SQLITE_IN_PRODUCTION = env.bool("ALLOW_SQLITE_IN_PRODUCTION", default=False)
MAIL_ALLOW_CONSOLE = env.bool("MAIL_ALLOW_CONSOLE", default=False)

# --- Gmail OAuth (Track B) ---
GOOGLE_CLIENT_ID = env.str("GOOGLE_CLIENT_ID", default="")
GOOGLE_CLIENT_SECRET = env.str("GOOGLE_CLIENT_SECRET", default="")
GOOGLE_REDIRECT_URI = env.str("GOOGLE_REDIRECT_URI", default="http://localhost:8000/auth/google/callback")
GMAIL_SYNC_ENABLED = env.bool("GMAIL_SYNC_ENABLED", default=False)

# Set only behind a reverse proxy that appends X-Forwarded-For.
TRUST_PROXY = env.bool("TRUST_PROXY", default=False)

# Public "Try the demo" button. Disable for real deployments.
DEMO_ENABLED = env.bool("DEMO_ENABLED", default=True)
