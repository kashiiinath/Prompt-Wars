from __future__ import annotations

import logging
from dataclasses import dataclass
from fastapi import Depends, HTTPException, Request, status
from firebase_admin import auth as firebase_auth

from app.config import settings
from app.store import init_firebase_admin

logger = logging.getLogger("mission_x.auth")


@dataclass
class AuthenticatedUser:
    uid: str
    email: str | None = None
    name: str | None = None
    is_dev_user: bool = False


async def get_current_user(request: Request) -> AuthenticatedUser:
    """
    Validate Firebase ID token from Authorization: Bearer <token>.
    Falls back to a deterministic local dev user ONLY when Firebase Admin
    is not configured AND ALLOW_DEV_AUTH=true.
    """
    auth_header = request.headers.get("Authorization", "")
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()

    # Also support ?token=... for EventSource (SSE) where headers cannot be set natively
    if not token:
        token = request.query_params.get("token", "").strip()

    firebase_ready = init_firebase_admin()

    if firebase_ready:
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Firebase authentication token.",
            )
        # Allow explicit dev-mode token only if ALLOW_DEV_AUTH=true and token == "dev-local-token"
        if settings.allow_dev_auth and token == "dev-local-token":
            return AuthenticatedUser(
                uid="dev-user-local",
                email="commander@missionx.local",
                name="Local Commander",
                is_dev_user=True,
            )
        try:
            decoded = firebase_auth.verify_id_token(token)
            return AuthenticatedUser(
                uid=decoded["uid"],
                email=decoded.get("email"),
                name=decoded.get("name") or decoded.get("email"),
                is_dev_user=False,
            )
        except Exception as exc:
            logger.warning("Firebase token verification failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Firebase authentication token.",
            )

    # Firebase Admin not configured
    if settings.allow_dev_auth:
        dev_uid = request.headers.get("X-Dev-User-Id") or "dev-user-local"
        return AuthenticatedUser(
            uid=dev_uid,
            email="commander@missionx.local",
            name="Local Commander",
            is_dev_user=True,
        )

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Authentication is not configured on the server.",
    )

