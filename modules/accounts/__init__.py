"""Accounts feature module: login page, register, login, logout."""

from .module import accounts as module
from . import routes  # noqa: F401  # importing registers routes on `module`

__all__ = ["module"]
