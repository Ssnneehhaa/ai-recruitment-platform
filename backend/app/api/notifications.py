from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
)

from app.api.auth import require_role
from app.db.local_db import get_connection


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


# ============================================================
# AUTH HELPERS
# ============================================================

def _require_candidate_or_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {
            "candidate",
            "admin",
        },
    )


def _verify_candidate_access(
    authorization: str | None,
    candidate_id: str,
):
    session = _require_candidate_or_admin(
        authorization
    )

    if (
        session["role"] == "candidate"
        and session["user_id"]
        != candidate_id
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "You can only access "
                "your own notifications."
            ),
        )

    return session


# ============================================================
# HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _ensure_notifications_table() -> None:
    connection = get_connection()

    try:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notifications (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                type TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                read INTEGER NOT NULL DEFAULT 0,
                related_job_id TEXT,
                related_application_id TEXT,
                created_at TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_notifications_candidate
            ON notifications(candidate_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_notifications_created
            ON notifications(created_at)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_notifications_read
            ON notifications(
                candidate_id,
                read
            )
            """
        )

        connection.commit()

    finally:
        connection.close()


_ensure_notifications_table()


# ============================================================
# CREATE NOTIFICATION
# ============================================================

@router.post("")
def create_notification(
    candidate_id: str,
    type: str,
    title: str,
    message: str,
    related_job_id: str | None = None,
    related_application_id: str | None = None,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Create a notification.

    Candidate:
        Can create only for themselves.

    Admin:
        Can create for any candidate.

    In the production architecture this endpoint can later
    become internal-only and notification creation can be
    performed directly by trusted backend services.
    """

    _verify_candidate_access(
        authorization,
        candidate_id,
    )

    notification_id = str(
        uuid.uuid4()
    )

    now = _now()

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO notifications (
                id,
                candidate_id,
                type,
                title,
                message,
                read,
                related_job_id,
                related_application_id,
                created_at
            )
            VALUES (
                ?, ?, ?, ?, ?, 0, ?, ?, ?
            )
            """,
            (
                notification_id,
                candidate_id,
                type,
                title,
                message,
                related_job_id,
                related_application_id,
                now,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "notification_id": notification_id,
    }


# ============================================================
# LIST CANDIDATE NOTIFICATIONS
# ============================================================

@router.get("")
def get_candidate_notifications(
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    _verify_candidate_access(
        authorization,
        candidate_id,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                candidate_id,
                type,
                title,
                message,
                read,
                related_job_id,
                related_application_id,
                created_at
            FROM notifications
            WHERE candidate_id = ?
            ORDER BY created_at DESC
            """,
            (candidate_id,),
        ).fetchall()

    finally:
        connection.close()

    return {
        "candidate_id": candidate_id,

        "count": len(
            rows
        ),

        "unread_count": sum(
            1
            for row in rows
            if not bool(
                row["read"]
            )
        ),

        "notifications": [
            {
                "id": row["id"],

                "type": row["type"],

                "title": row["title"],

                "message": row["message"],

                "read": bool(
                    row["read"]
                ),

                "related_job_id": row[
                    "related_job_id"
                ],

                "related_application_id": row[
                    "related_application_id"
                ],

                "created_at": row[
                    "created_at"
                ],
            }
            for row in rows
        ],
    }


# ============================================================
# MARK ONE AS READ
# ============================================================

@router.patch(
    "/{notification_id}/read"
)
def mark_notification_read(
    notification_id: str,
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    _verify_candidate_access(
        authorization,
        candidate_id,
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT id
            FROM notifications
            WHERE id = ?
              AND candidate_id = ?
            """,
            (
                notification_id,
                candidate_id,
            ),
        )

        row = cursor.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Notification not found.",
            )

        connection.execute(
            """
            UPDATE notifications
            SET read = 1
            WHERE id = ?
              AND candidate_id = ?
            """,
            (
                notification_id,
                candidate_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "notification_id": notification_id,
        "read": True,
    }


# ============================================================
# MARK ALL AS READ
# ============================================================

@router.patch(
    "/read-all"
)
def mark_all_notifications_read(
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    _verify_candidate_access(
        authorization,
        candidate_id,
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE notifications
            SET read = 1
            WHERE candidate_id = ?
            """,
            (candidate_id,),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "candidate_id": candidate_id,
    }