"""Gmail OAuth integration: connect, callback, disconnect."""

from .module import gmail as module
from . import routes  # noqa: F401

__all__ = ["module"]
