from __future__ import annotations

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
)

from app.db.local_db import get_connection
from app.api.auth import require_role


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


# ============================================================
# HELPERS
# ============================================================

def _safe_count(
    connection,
    query: str,
    params: tuple = (),
) -> int:
    try:
        row = connection.execute(
            query,
            params,
        ).fetchone()

        if row is None:
            return 0

        return int(row[0] or 0)

    except Exception:
        return 0


def _require_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {"admin"},
    )


# ============================================================
# DASHBOARD
# ============================================================

@router.get("/dashboard")
def admin_dashboard(
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    connection = get_connection()

    try:

        candidates = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM candidate_profiles
            """,
        )

        resumes = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM resumes
            """,
        )

        jobs = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM jobs
            """,
        )

        applications = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM applications
            """,
        )

        reels = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM reels
            """,
        )

        published_reels = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM reels
            WHERE published = 1
            """,
        )

        conversations = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM conversations
            """,
        )

        messages = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM messages
            """,
        )

        unread_messages = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM messages
            WHERE read = 0
            """,
        )

        pending_reels = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM reels
            WHERE moderation_status = 'pending'
            """,
        )

        return {
            "status": "success",
            "dashboard": {
                "candidates": candidates,
                "resumes": resumes,
                "jobs": jobs,
                "applications": applications,
                "reels": reels,
                "published_reels": published_reels,
                "conversations": conversations,
                "messages": messages,
                "unread_messages": unread_messages,
                "pending_reels": pending_reels,
            },
        }

    finally:
        connection.close()


# ============================================================
# CANDIDATES
# ============================================================

@router.get("/candidates")
def admin_candidates(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                full_name,
                email,
                phone,
                location,
                discoverable,
                created_at,
                updated_at
            FROM candidate_profiles
            ORDER BY created_at DESC
            LIMIT ?
            OFFSET ?
            """,
            (
                limit,
                offset,
            ),
        ).fetchall()

        total = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM candidate_profiles
            """,
        )

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "candidates": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# EMPLOYERS
# ============================================================

@router.get("/employers")
def admin_employers(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    """
    The current local schema does not have a dedicated
    employers table.

    For the MVP, employers are inferred from employer_id
    values used by reels and conversations.
    """

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        employer_ids = connection.execute(
            """
            SELECT employer_id
            FROM reels
            WHERE employer_id IS NOT NULL

            UNION

            SELECT employer_id
            FROM conversations
            WHERE employer_id IS NOT NULL

            ORDER BY employer_id
            LIMIT ?
            OFFSET ?
            """,
            (
                limit,
                offset,
            ),
        ).fetchall()

        employers = []

        for row in employer_ids:
            employers.append(
                {
                    "employer_id": row[
                        "employer_id"
                    ],
                }
            )

        total_row = connection.execute(
            """
            SELECT COUNT(*)
            FROM (
                SELECT employer_id
                FROM reels
                WHERE employer_id IS NOT NULL

                UNION

                SELECT employer_id
                FROM conversations
                WHERE employer_id IS NOT NULL
            )
            """,
        ).fetchone()

        total = int(
            total_row[0] or 0
        )

        return {
            "status": "success",
            "count": len(employers),
            "total": total,
            "employers": employers,
        }

    finally:
        connection.close()


# ============================================================
# JOBS
# ============================================================

@router.get("/jobs")
def admin_jobs(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                title,
                description,
                location,
                created_at,
                updated_at
            FROM jobs
            ORDER BY created_at DESC
            LIMIT ?
            OFFSET ?
            """,
            (
                limit,
                offset,
            ),
        ).fetchall()

        total = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM jobs
            """,
        )

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "jobs": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# APPLICATIONS
# ============================================================

@router.get("/applications")
def admin_applications(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                a.id,
                a.candidate_id,
                a.job_id,
                a.resume_id,
                a.status,
                a.created_at,
                a.updated_at,

                c.full_name AS candidate_name,
                c.email AS candidate_email,

                j.title AS job_title,
                j.location AS job_location

            FROM applications a

            LEFT JOIN candidate_profiles c
                ON c.id = a.candidate_id

            LEFT JOIN jobs j
                ON j.id = a.job_id

            ORDER BY a.created_at DESC

            LIMIT ?
            OFFSET ?
            """,
            (
                limit,
                offset,
            ),
        ).fetchall()

        total = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM applications
            """,
        )

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "applications": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# REELS
# ============================================================

@router.get("/reels")
def admin_reels(
    limit: int = 50,
    offset: int = 0,
    moderation_status: str | None = None,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        if moderation_status:

            rows = connection.execute(
                """
                SELECT
                    r.*,
                    j.title AS job_title,
                    j.location AS job_location
                FROM reels r

                LEFT JOIN jobs j
                    ON j.id = r.job_id

                WHERE r.moderation_status = ?

                ORDER BY r.created_at DESC

                LIMIT ?
                OFFSET ?
                """,
                (
                    moderation_status,
                    limit,
                    offset,
                ),
            ).fetchall()

            total_row = connection.execute(
                """
                SELECT COUNT(*)
                FROM reels
                WHERE moderation_status = ?
                """,
                (
                    moderation_status,
                ),
            ).fetchone()

        else:

            rows = connection.execute(
                """
                SELECT
                    r.*,
                    j.title AS job_title,
                    j.location AS job_location
                FROM reels r

                LEFT JOIN jobs j
                    ON j.id = r.job_id

                ORDER BY r.created_at DESC

                LIMIT ?
                OFFSET ?
                """,
                (
                    limit,
                    offset,
                ),
            ).fetchall()

            total_row = connection.execute(
                """
                SELECT COUNT(*)
                FROM reels
                """,
            ).fetchone()

        total = int(
            total_row[0] or 0
        )

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "reels": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# CONVERSATIONS
# ============================================================

@router.get("/conversations")
def admin_conversations(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                c.*,
                cp.full_name AS candidate_name
            FROM conversations c

            LEFT JOIN candidate_profiles cp
                ON cp.id = c.candidate_id

            ORDER BY c.updated_at DESC

            LIMIT ?
            OFFSET ?
            """,
            (
                limit,
                offset,
            ),
        ).fetchall()

        total = _safe_count(
            connection,
            """
            SELECT COUNT(*)
            FROM conversations
            """,
        )

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "conversations": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# NOTIFICATIONS
# ============================================================

@router.get("/notifications")
def admin_notifications(
    limit: int = 50,
    offset: int = 0,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    limit = max(
        1,
        min(limit, 200),
    )

    offset = max(
        0,
        offset,
    )

    connection = get_connection()

    try:

        try:
            rows = connection.execute(
                """
                SELECT *
                FROM notifications
                ORDER BY created_at DESC
                LIMIT ?
                OFFSET ?
                """,
                (
                    limit,
                    offset,
                ),
            ).fetchall()

            total = _safe_count(
                connection,
                """
                SELECT COUNT(*)
                FROM notifications
                """,
            )

        except Exception:
            rows = []
            total = 0

        return {
            "status": "success",
            "count": len(rows),
            "total": total,
            "notifications": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# REEL MODERATION
# ============================================================

@router.patch(
    "/reels/{reel_id}/moderation"
)
def update_reel_moderation(
    reel_id: str,
    moderation_status: str,
    authorization: str | None = Header(
        default=None
    ),
):
    _require_admin(
        authorization
    )

    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
    }

    normalized_status = (
        moderation_status
        .strip()
        .lower()
    )

    if normalized_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid moderation_status. "
                "Use pending, approved, or rejected."
            ),
        )

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT *
            FROM reels
            WHERE id = ?
            """,
            (reel_id,),
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Reel not found.",
            )

        connection.execute(
            """
            UPDATE reels
            SET
                moderation_status = ?,
                published = CASE
                    WHEN ? = 'approved'
                        THEN published
                    ELSE 0
                END,
                updated_at = datetime('now')
            WHERE id = ?
            """,
            (
                normalized_status,
                normalized_status,
                reel_id,
            ),
        )

        connection.commit()

        updated = connection.execute(
            """
            SELECT *
            FROM reels
            WHERE id = ?
            """,
            (reel_id,),
        ).fetchone()

        return {
            "status": "success",
            "message": (
                "Reel moderation status updated."
            ),
            "reel": dict(updated),
        }

    finally:
        connection.close()
