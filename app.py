"""Application factory: settings, Inertia, static files, and module mounts.

Run with: flaxon run app:app --reload   (or: uvicorn app:app --reload)
"""

from flaxon import Flaxon
from flaxon_inertia import InertiaPlugin

from core import app_setup
from core.webhook_csrf import WebhookCsrfBypass
from modules.accounts import module as accounts
from modules.inbound import module as inbound
from modules.mail import module as mail
from modules.realtime.routes import register as register_realtime

app = Flaxon.from_settings()
settings = app.settings
app_setup.set_app(app)

# Must be registered BEFORE InertiaPlugin.init_app: the first middleware added
# is the outermost, so this runs before the plugin's CSRFMiddleware.
app.add_middleware(
    WebhookCsrfBypass,
    secret_key=settings.SECRET_KEY,
    path_prefix="/webhooks/",
)

app_setup.set_inertia(
    InertiaPlugin(
        root_template=str(settings.BASE_DIR / "templates" / "app.html"),
        asset_version="1",
        csrf_secret=settings.SECRET_KEY,
        secure_cookies=not settings.DEBUG,
    ).init_app(app)
)

app.mount_static("/static", str(settings.BASE_DIR / "static"))

app.mount_module(accounts, prefix="")
app.mount_module(mail, prefix="")
app.mount_module(inbound, prefix="")

register_realtime(app)
