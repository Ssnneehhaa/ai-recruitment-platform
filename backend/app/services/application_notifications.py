from __future__ import annotations

from datetime import datetime, timezone

from app.db.local_db import get_connection


STATUS_LABELS = {
    "submitted": "Submitted",
    "under_review": "Under Review",
    "shortlisted": "Shortlisted",
    "interview": "Interview",
    "offer": "Offer",
    "rejected": "Rejected",
    "withdrawn": "Withdrawn",
}


def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def create_application_status_notification(
    application_id: str,
    new_status: str,
) -> dict:
    """
    Create a candidate notification whenever an employer
    changes the application stage.

    This keeps application status and candidate notification
    connected through the same canonical application record.
    """

    connection = get_connection()

    try:
        application = connection.execute(
            """
            SELECT
                a.id,
                a.candidate_id,
                a.job_id,
                a.status,
                j.title AS job_title,
                j.company_name
            FROM applications a

            LEFT JOIN job_catalog j
                ON j.id = a.job_id

            WHERE a.id = ?
            """,
            (application_id,),
        ).fetchone()

        if application is None:
            return {
                "created": False,
                "reason": "application_not_found",
            }

        candidate_id = application[
            "candidate_id"
        ]

        job_id = application[
            "job_id"
        ]

        job_title = (
            application["job_title"]
            or "the job"
        )

        label = STATUS_LABELS.get(
            new_status,
            new_status.replace(
                "_",
                " ",
            ).title(),
        )

        title = "Application Update"

        message = (
            f"Your application for "
            f"{job_title} is now "
            f"{label}."
        )

        # ----------------------------------------------------
        # Avoid creating duplicate notifications when an
        # employer saves the same status again.
        # ----------------------------------------------------

        existing = connection.execute(
            """
            SELECT id
            FROM notifications
            WHERE candidate_id = ?
              AND related_application_id = ?
              AND type = 'application_status'
              AND message = ?
            LIMIT 1
            """,
            (
                candidate_id,
                application_id,
                message,
            ),
        ).fetchone()

        if existing is not None:
            return {
                "created": False,
                "notification_id": existing[
                    "id"
                ],
                "reason": "duplicate",
            }

        notification_id = (
            f"application-{application_id}"
            f"-{new_status}"
            f"-{int(datetime.now(timezone.utc).timestamp())}"
        )

        now = _now()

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
                "application_status",
                title,
                message,
                job_id,
                application_id,
                now,
            ),
        )

        connection.commit()

        return {
            "created": True,
            "notification_id": notification_id,
            "candidate_id": candidate_id,
            "application_id": application_id,
            "job_id": job_id,
            "status": new_status,
            "message": message,
        }

    finally:
        connection.close()