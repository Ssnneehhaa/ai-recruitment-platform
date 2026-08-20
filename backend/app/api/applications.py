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


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/applications",
    tags=["Applications"],
)


# ============================================================
# AUTH
# ============================================================

def _require_candidate(
    authorization: str | None,
    candidate_id: str,
):
    session = require_role(
        authorization,
        {
            "candidate",
            "admin",
        },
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
                "your own applications."
            ),
        )

    return session


def _require_application_access(
    authorization: str | None,
    candidate_id: str,
):
    return _require_candidate(
        authorization,
        candidate_id,
    )


# ============================================================
# HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _ensure_applications_table() -> None:
    """
    Create the applications table if needed and migrate
    older local SQLite schemas safely.
    """

    connection = get_connection()

    try:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                resume_id TEXT NOT NULL,
                resume_version INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'submitted',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        columns = connection.execute(
            """
            PRAGMA table_info(applications)
            """
        ).fetchall()

        existing_columns = {
            row["name"]
            for row in columns
        }

        if (
            "resume_version"
            not in existing_columns
        ):

            connection.execute(
                """
                ALTER TABLE applications
                ADD COLUMN resume_version
                INTEGER NOT NULL DEFAULT 1
                """
            )

        if (
            "resume_id"
            not in existing_columns
        ):

            connection.execute(
                """
                ALTER TABLE applications
                ADD COLUMN resume_id TEXT
                """
            )

        columns = connection.execute(
            """
            PRAGMA table_info(applications)
            """
        ).fetchall()

        existing_columns = {
            row["name"]
            for row in columns
        }

        if (
            "resume_version"
            in existing_columns
        ):

            connection.execute(
                """
                UPDATE applications
                SET resume_version = 1
                WHERE resume_version IS NULL
                """
            )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_applications_candidate
            ON applications(candidate_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_applications_job
            ON applications(job_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_applications_candidate_job
            ON applications(
                candidate_id,
                job_id
            )
            """
        )

        connection.commit()

    finally:
        connection.close()


# Run once when this module is loaded.
_ensure_applications_table()


# ============================================================
# APPLY TO JOB
# ============================================================

@router.post(
    "/jobs/{job_id}/apply"
)
def apply_to_job(
    job_id: str,
    candidate_id: str,
    resume_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Candidate applies to a published job using one
    of their own active resumes.
    """

    _require_candidate(
        authorization,
        candidate_id,
    )

    connection = get_connection()

    try:

        # ----------------------------------------------------
        # Verify job
        # ----------------------------------------------------

        job = connection.execute(
            """
            SELECT
                id,
                title,
                company_name
            FROM job_catalog
            WHERE id = ?
              AND published = 1
            """,
            (job_id,),
        ).fetchone()

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Job not found.",
            )

        # ----------------------------------------------------
        # Verify candidate resume ownership
        # ----------------------------------------------------

        resume = connection.execute(
            """
            SELECT
                id,
                candidate_id,
                filename,
                version,
                active
            FROM resumes
            WHERE id = ?
              AND candidate_id = ?
            """,
            (
                resume_id,
                candidate_id,
            ),
        ).fetchone()

        if resume is None:
            raise HTTPException(
                status_code=404,
                detail="Selected resume not found.",
            )

        if not bool(
            resume["active"]
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "The selected resume is not active."
                ),
            )

        # ----------------------------------------------------
        # Prevent duplicate application
        # ----------------------------------------------------

        existing = connection.execute(
            """
            SELECT
                id,
                status,
                resume_id,
                resume_version
            FROM applications
            WHERE candidate_id = ?
              AND job_id = ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (
                candidate_id,
                job_id,
            ),
        ).fetchone()

        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": (
                        "You have already applied "
                        "to this job."
                    ),
                    "application_id": existing[
                        "id"
                    ],
                    "status": existing[
                        "status"
                    ],
                    "resume_id": existing[
                        "resume_id"
                    ],
                    "resume_version": existing[
                        "resume_version"
                    ],
                },
            )

        # ----------------------------------------------------
        # Create application
        # ----------------------------------------------------

        application_id = str(
            uuid.uuid4()
        )

        now = _now()

        connection.execute(
            """
            INSERT INTO applications (
                id,
                candidate_id,
                job_id,
                resume_id,
                resume_version,
                status,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                application_id,
                candidate_id,
                job_id,
                resume_id,
                int(
                    resume["version"]
                ),
                "submitted",
                now,
                now,
            ),
        )

        connection.commit()

        return {
            "status": "success",
            "application_id": application_id,
            "candidate_id": candidate_id,
            "job_id": job_id,
            "job_title": job[
                "title"
            ],
            "company_name": job[
                "company_name"
            ],
            "resume_id": resume_id,
            "resume_filename": resume[
                "filename"
            ],
            "resume_version": int(
                resume["version"]
            ),
            "application_status": "submitted",
            "created_at": now,
        }

    finally:
        connection.close()


# ============================================================
# GET CANDIDATE APPLICATIONS
# ============================================================

@router.get("")
def get_candidate_applications(
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    _require_application_access(
        authorization,
        candidate_id,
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
                a.resume_version,
                a.status,
                a.created_at,
                a.updated_at,

                j.title AS job_title,
                j.company_name AS company_name,
                j.location AS location,
                j.work_mode AS work_mode

            FROM applications a

            LEFT JOIN job_catalog j
                ON j.id = a.job_id

            WHERE a.candidate_id = ?

            ORDER BY a.created_at DESC
            """,
            (candidate_id,),
        ).fetchall()

        return {
            "candidate_id": candidate_id,
            "count": len(rows),
            "applications": [
                {
                    "id": row["id"],

                    "job_id": row[
                        "job_id"
                    ],

                    "job_title": (
                        row["job_title"]
                        or ""
                    ),

                    "company_name": (
                        row["company_name"]
                        or ""
                    ),

                    "location": (
                        row["location"]
                        or ""
                    ),

                    "work_mode": (
                        row["work_mode"]
                        or None
                    ),

                    "resume_id": (
                        row["resume_id"]
                    ),

                    "resume_version": int(
                        row["resume_version"]
                        or 1
                    ),

                    "status": (
                        row["status"]
                        or "submitted"
                    ),

                    "created_at": (
                        row["created_at"]
                    ),

                    "updated_at": (
                        row["updated_at"]
                    ),
                }
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# GET SINGLE APPLICATION
# ============================================================

@router.get(
    "/{application_id}"
)
def get_application(
    application_id: str,
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    _require_application_access(
        authorization,
        candidate_id,
    )

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT
                a.id,
                a.candidate_id,
                a.job_id,
                a.resume_id,
                a.resume_version,
                a.status,
                a.created_at,
                a.updated_at,

                j.title AS job_title,
                j.company_name AS company_name,
                j.location AS location,
                j.work_mode AS work_mode

            FROM applications a

            LEFT JOIN job_catalog j
                ON j.id = a.job_id

            WHERE a.id = ?
              AND a.candidate_id = ?
            """,
            (
                application_id,
                candidate_id,
            ),
        ).fetchone()

    finally:
        connection.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found.",
        )

    return {
        "id": row["id"],

        "candidate_id": row[
            "candidate_id"
        ],

        "job_id": row[
            "job_id"
        ],

        "job_title": (
            row["job_title"]
            or ""
        ),

        "company_name": (
            row["company_name"]
            or ""
        ),

        "location": (
            row["location"]
            or ""
        ),

        "work_mode": (
            row["work_mode"]
            or None
        ),

        "resume_id": row[
            "resume_id"
        ],

        "resume_version": int(
            row["resume_version"]
            or 1
        ),

        "status": (
            row["status"]
            or "submitted"
        ),

        "created_at": row[
            "created_at"
        ],

        "updated_at": row[
            "updated_at"
        ],
    }