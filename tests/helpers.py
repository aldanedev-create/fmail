import json
import re
from html import unescape

from httpx import AsyncClient, Response


async def csrf(client: AsyncClient) -> dict[str, str]:
    """Return the X-XSRF-TOKEN header dict for a mutation request."""
    await client.get("/login")
    token = client.cookies.get("XSRF-TOKEN")
    return {"X-XSRF-TOKEN": token} if token else {}


def page_props(response: Response) -> dict:
    """Extract Inertia page props from a followed HTML response body."""
    m = re.search(r'data-page="([^"]*)"', response.text)
    if not m:
        return {}
    try:
        page = json.loads(unescape(m.group(1)))
    except json.JSONDecodeError:
        return {}
    return page.get("props", {})


from contextlib import contextmanager


@contextmanager
def orm_bound():
    """Bind the app's ORM context for direct model queries in tests.

    Flaxon runs model queries in an app-local ORM context during HTTP requests.
    For standalone work, bind the same context with app.db.bind().
    """
    from app import app

    with app.db.bind():
        yield
