"""Service-layer error types.

These are *user-facing validation* errors — the caller (REST route or LLM
endpoint) is expected to surface the message to the user and return a 4xx, never
a 500. Programming errors and infrastructure failures propagate as usual.
"""

from __future__ import annotations


class TradeValidationError(ValueError):
    """A trade could not be executed for a user-correctable reason.

    Examples: unknown ticker with no market price, insufficient cash for a buy,
    insufficient shares for a sell, non-positive quantity, invalid side.

    Callers should treat this as a 400 Bad Request (or equivalent) and show
    ``str(error)`` to the user.
    """
