"""Inbound webhook module."""

from .module import inbound as module
from . import routes  # noqa: F401

__all__ = ["module"]
