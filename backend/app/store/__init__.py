from __future__ import annotations

import json
import logging
from functools import lru_cache

import firebase_admin
from firebase_admin import credentials

from app.config import settings
from app.store.base import PersistenceStore
from app.store.local_store import LocalJsonStore

logger = logging.getLogger("mission_x.store")

_firebase_initialized = False


def init_firebase_admin() -> bool:
    """Initialize Firebase Admin SDK once if credentials are configured."""
    global _firebase_initialized
    if _firebase_initialized or firebase_admin._apps:
        _firebase_initialized = True
        return True

    try:
        if settings.firebase_service_account_json:
            raw = settings.firebase_service_account_json.strip()
            if raw.startswith("{"):
                cred = credentials.Certificate(json.loads(raw))
            else:
                cred = credentials.Certificate(raw)
            firebase_admin.initialize_app(
                cred,
                {"projectId": settings.firebase_project_id} if settings.firebase_project_id else None,
            )
            _firebase_initialized = True
            logger.info("Firebase Admin initialized via FIREBASE_SERVICE_ACCOUNT_JSON")
            return True

        if settings.google_application_credentials:
            cred = credentials.Certificate(settings.google_application_credentials)
            firebase_admin.initialize_app(
                cred,
                {"projectId": settings.firebase_project_id} if settings.firebase_project_id else None,
            )
            _firebase_initialized = True
            logger.info("Firebase Admin initialized via GOOGLE_APPLICATION_CREDENTIALS")
            return True

        if settings.firebase_project_id:
            firebase_admin.initialize_app(
                options={"projectId": settings.firebase_project_id}
            )
            _firebase_initialized = True
            logger.info("Firebase Admin initialized via Application Default Credentials")
            return True
    except Exception as exc:
        logger.warning("Firebase Admin initialization skipped/failed: %s", exc)

    return False


@lru_cache(maxsize=1)
def get_store() -> PersistenceStore:
    if init_firebase_admin():
        try:
            from app.store.firestore_store import FirestoreStore

            return FirestoreStore()
        except Exception as exc:
            logger.warning("Firestore unavailable, falling back to LocalJsonStore: %s", exc)
    return LocalJsonStore()

