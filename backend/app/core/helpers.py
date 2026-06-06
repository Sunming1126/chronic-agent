"""Shared utility functions for the application."""

from sqlalchemy.orm import Session
from typing import Optional
import logging
import math

from ..models.ai_preference import AiPreference
from ..models.system_event import SystemEvent

logger = logging.getLogger(__name__)


def check_user_preference(db: Session, user_id: int, key: str) -> Optional[str]:
    """Query AiPreference table for a user's setting.

    Args:
        db: Database session.
        user_id: The user whose preference to look up.
        key: The preference column name (e.g. "daily_summary",
             "auto_drive_enabled").

    Returns:
        The string representation of the preference value, or None if the
        user has no preference record or the key does not exist.
    """
    try:
        pref = db.query(AiPreference).filter(
            AiPreference.user_id == user_id
        ).first()
        if pref is None:
            return None
        if not hasattr(pref, key):
            logger.warning(
                "Unknown preference key '%s' for user %d", key, user_id
            )
            return None
        value = getattr(pref, key)
        return str(value) if value is not None else None
    except Exception:
        logger.exception(
            "Failed to check preference '%s' for user %d", key, user_id
        )
        return None


def log_system_event(
    db: Session,
    event_type: str,
    source: str,
    payload: dict,
    user_id: int = None,
) -> None:
    """Create a SystemEvent record.

    Args:
        db: Database session.
        event_type: Type of the event (e.g. "alert_created").
        source: Origin of the event (e.g. "scheduler", "api", "agent").
        payload: Arbitrary JSON-serialisable data attached to the event.
        user_id: Optional target user id associated with the event.
    """
    try:
        event = SystemEvent(
            event_type=event_type,
            source=source,
            target_user_id=user_id,
            payload=payload,
            result="success",
        )
        db.add(event)
        db.commit()
        logger.info(
            "System event logged: type=%s source=%s user=%s",
            event_type,
            source,
            user_id,
        )
    except Exception:
        db.rollback()
        logger.exception(
            "Failed to log system event: type=%s source=%s", event_type, source
        )


def paginate_query(query, page: int, page_size: int) -> dict:
    """Paginate a SQLAlchemy query.

    Args:
        query: A SQLAlchemy query object.
        page: 1-based page number.
        page_size: Number of items per page.

    Returns:
        A dict with keys ``items``, ``total``, ``page``, ``page_size``,
        and ``total_pages``.
    """
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
