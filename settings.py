from pathlib import Path

from flaxon.config import env

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR
env.load(BASE_DIR / ".env")

PROJECT_NAME = "mail"
DEBUG = env.bool("FLAXON_DEBUG", default=True)
SECRET_KEY = env.str("FLAXON_SECRET_KEY")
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

INBOUND_WEBHOOK_SECRET = env.str("INBOUND_WEBHOOK_SECRET", default="dev-secret-change-me")

ATTACHMENTS_DIR = env.str("ATTACHMENTS_DIR", default=str(BASE_DIR / "data" / "attachments"))
