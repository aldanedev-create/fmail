"""Process-wide singletons shared by the feature modules.

app.py owns construction; modules read the app and the Inertia plugin through
these accessors so importing a module never triggers a circular import back
into app.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from flaxon import Flaxon
    from flaxon_inertia import InertiaPlugin

_app: Any | None = None
_inertia: Any | None = None


def set_app(app: "Flaxon") -> None:
    global _app
    _app = app


def get_app() -> "Flaxon":
    if _app is None:
        raise RuntimeError("app_setup.set_app() has not been called yet")
    return _app


def set_inertia(inertia: "InertiaPlugin") -> None:
    global _inertia
    _inertia = inertia


def get_inertia() -> "InertiaPlugin":
    if _inertia is None:
        raise RuntimeError("app_setup.set_inertia() has not been called yet")
    return _inertia
