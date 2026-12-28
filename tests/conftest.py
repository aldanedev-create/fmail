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
    os.environ.setdefault("FLAXON_SECRET_KEY", "test-secret-not-for-prod")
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
