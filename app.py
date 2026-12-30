"""Application factory: settings, Inertia, static files, and module mounts."""

from flaxon import Flaxon
from flaxon.middleware import (
    BodyLimitMiddleware,
    LoggingMiddleware,
    TimeoutMiddleware,
    TrustedHostsMiddleware,
)
from flaxon.websocket import WebSocketOriginMiddleware
from flaxon_inertia import InertiaPlugin

from core import app_setup
from core.prod_checks import validate_production_settings
from core.webhook_csrf import WebhookCsrfBypass
from modules.accounts import module as accounts
from modules.inbound import module as inbound
from modules.gmail import module as gmail_module
from modules.mail import module as mail
from modules.settings import module as settings_module
from modules.teams import module as teams_module
from modules.realtime.routes import register as register_realtime

app = Flaxon.from_settings()
settings = app.settings
app_setup.set_app(app)

validate_production_settings(settings)

# Middleware ordering: first added = outermost.
if settings.WS_ALLOWED_ORIGINS:
    app.add_middleware(WebSocketOriginMiddleware, allowed_origins=settings.WS_ALLOWED_ORIGINS)
else:
    app.add_middleware(WebSocketOriginMiddleware)

if not settings.DEBUG:
    app.add_middleware(TrustedHostsMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
    app.add_middleware(BodyLimitMiddleware, max_size=12 * 1024 * 1024)  # 10 MB file + form overhead
    app.add_middleware(TimeoutMiddleware, timeout=30)
    app.add_middleware(LoggingMiddleware, log_headers=False, log_body=False)

# Exempt /webhooks/* from Inertia CSRF. Must be before InertiaPlugin.init_app.
app.add_middleware(
    WebhookCsrfBypass,
    secret_key=settings.SECRET_KEY,
    path_prefix="/webhooks/",
)

app_setup.set_inertia(
    InertiaPlugin(
        root_template=str(settings.BASE_DIR / "templates" / "app.html"),
        asset_version="1",
        encrypt_history=True,
        csrf_secret=settings.SECRET_KEY,
        secure_cookies=not settings.DEBUG,
    ).init_app(app)
)

app.mount_static("/static", str(settings.BASE_DIR / "static"))

app.mount_module(accounts, prefix="")
app.mount_module(mail, prefix="")
app.mount_module(gmail_module, prefix="")
app.mount_module(settings_module, prefix="")
app.mount_module(teams_module, prefix="")
app.mount_module(inbound, prefix="")

register_realtime(app)
