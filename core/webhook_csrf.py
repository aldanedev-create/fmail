"""Exempt the inbound webhook path from Inertia's CSRF check.

Flaxon 0.4.0's CSRFMiddleware has no path-exclusion API, and flaxon-inertia
installs it for every unsafe request when csrf_secret is set. External mail
providers cannot carry a browser session or CSRF token, so for /webhooks/ we
synthesize a freshly signed token into the request headers before CSRFMiddleware
runs. The webhook still authenticates with its own HMAC signature; this only
satisfies the CSRF layer.
"""

from flaxon.security.csrf import CSRF


class WebhookCsrfBypass:
    def __init__(self, app, secret_key: str, path_prefix: str = "/webhooks/"):
        self.app = app
        self.csrf = CSRF(secret_key)
        self.path_prefix = path_prefix

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http" and scope.get("path", "").startswith(self.path_prefix):
            token = self.csrf.generate_token().encode("latin-1")
            headers = [
                (k, v) for k, v in scope.get("headers", [])
                if k.lower() != b"x-xsrf-token"
            ]
            headers.append((b"x-xsrf-token", token))
            scope = {**scope, "headers": headers}
        await self.app(scope, receive, send)
