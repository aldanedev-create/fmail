import os
import subprocess
import sys

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient


@pytest.fixture(scope="session", autouse=True)
def test_env(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("db")
    os.environ["DATABASE_URL"] = f"sqlite://{tmp / 'test.sqlite3'}"
    os.environ["FLAXON_DEBUG"] = "1"
    os.environ.setdefault("FLAXON_SECRET_KEY", "test-secret-not-for-production-use-only-32-bytes-minimum")

    # Gmail OAuth — disabled in tests by default (routes mock-check anyway)
    os.environ.setdefault("GOOGLE_CLIENT_ID", "")
    os.environ.setdefault("GOOGLE_CLIENT_SECRET", "")
    os.environ.setdefault("GOOGLE_REDIRECT_URI", "http://testserver/auth/google/callback")
    os.environ.setdefault("GMAIL_SYNC_ENABLED", "0")
    os.environ["INBOUND_WEBHOOK_SECRET"] = "test-webhook-secret"
    subprocess.run(
        [sys.executable, "management.py", "migrate"],
        check=True,
        env=os.environ.copy(),
    )
    yield


@pytest_asyncio.fixture
async def client():
    from app import app

    async with LifespanManager(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            yield c


@pytest_asyncio.fixture
async def second_client(client):
    """A second browser session against the same app — separate cookie jar."""
    from app import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c


@pytest.fixture(autouse=True)
def reset_rate_limit():
    """Each test starts with a clean rate limiter so hammering in one test
    does not affect the next."""
    from core import rate_limit as rl
    rl.reset()
    yield
