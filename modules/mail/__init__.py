"""Mail feature module: mailbox, send, read/star/trash."""

from .module import mail as module
from . import routes  # noqa: F401  # importing registers routes on `module`

__all__ = ["module"]
