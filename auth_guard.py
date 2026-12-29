"""
auth_guard.py - Environment-based Admin Password Gate & Session Helpers.
Reads the admin password from CAREERCRAFT_ADMIN_PASSWORD or ADMIN_PASSWORD.
Never hardcodes a plaintext secret; fails closed if unset.
"""

import hmac
import os
from typing import MutableMapping, Any


def get_configured_admin_password() -> str:
    """Returns configured admin password from environment, or empty string if unset."""
    return (
        os.getenv("CAREERCRAFT_ADMIN_PASSWORD", "")
        or os.getenv("ADMIN_PASSWORD", "")
    )


def verify_admin_password(candidate: str) -> bool:
    """Constant-time verification against environment-configured admin password."""
    configured = get_configured_admin_password()
    if not configured or not candidate:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), configured.encode("utf-8"))


def is_admin_authenticated(session_state: MutableMapping[str, Any]) -> bool:
    """Returns True only when the session holds an authenticated admin role token."""
    return (
        session_state.get("admin_authenticated") is True
        and session_state.get("role") == "admin"
    )


def unlock_admin_session(session_state: MutableMapping[str, Any], admin_user_id: str = "admin") -> None:
    """Marks the current session as authenticated admin."""
    session_state["admin_authenticated"] = True
    session_state["role"] = "admin"
    session_state["admin_user_id"] = admin_user_id.strip() or "admin"


def lock_admin_session(session_state: MutableMapping[str, Any]) -> None:
    """Locks/logs out the admin session and reverts role to student."""
    session_state["admin_authenticated"] = False
    session_state["role"] = "student"
    session_state.pop("admin_user_id", None)
