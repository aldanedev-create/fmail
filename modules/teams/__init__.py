"""Shared team inboxes: create teams, add members, assign messages."""

from .module import teams as module
from . import routes  # noqa: F401

__all__ = ["module"]
