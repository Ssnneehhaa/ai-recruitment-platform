from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
)

from app.api.auth import require_role
from app.db.local_db import get_connection
from app.services.application_notifications import (
    create_application_status_notification,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/employer",
    tags=["Employer Applications"],
)


# ============================================================
# CONSTANTS
# ============================================================

ALLOWED_STATUSES = {
    "submitted",
    "under_review",
    "shortlisted",
    "interview",
    "offer",
    "rejected",
    "withdrawn",
}


# ============================================================
# AUTHENTICATION / AUTHORIZATION
# ============================================================

def _require_employer_or_admin(
    authorization: str | None,
):
    """
    Allow only authenticated employers or admins.
    """

    return require_role(
        authorization,
        {
            "employer",
            "admin",
        },
    )


def _table_columns(
    connection,
    table_name: str,
) -> set[str]:
    """
    Return the column names for a SQLite table.

    This lets us safely support the current local schema
    while also using employer_id when the table provides it.
    """

    try:
        rows = connection.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()

        return {
            row["name"]
            for row in rows
        }

    except Exception:
        return set()


def _get_job_for_access_check(
    connection,
    job_id: str,
):
    """
    Fetch the job record used by the current application.

    The existing employer application implementation uses
    job_catalog, so we preserve that behavior.
    """

    row = connection.execute(
        """
        SELECT *
        FROM job_catalog
        WHERE id = ?
        """,
        (job_id,),
    ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    return row


def _verify_job_access(
    connection,
    job_id: str,
    session: dict,
):
    """
    Verify that the authenticated employer can access
    this job.

    Admins can access everything.

    If job_catalog has employer_id, enforce ownership.

    If the current development schema does not yet contain
    employer_id on job_catalog, we preserve the existing
    employer workflow for authenticated employers rather
    than breaking the application.
    """

    job = _get_job_for_access_check(
        connection,
        job_id,
    )

    if session["role"] == "admin":
        return job

    job_columns = _table_columns(
        connection,
        "job_catalog",
    )

    if "employer_id" in job_columns:

        employer_id = (
            job["employer_id"]
            if "employer_id"
            in job.keys()
            else None
        )

        if (
            employer_id is not None
            and employer_id
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "You do not have access "
                    "to this job."
                ),
            )

    return job


# ============================================================
# HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _parse_json(
    value,
    default,
):
    """
    Convert JSON stored in SQLite into proper Python data.
    """

    if value is None:
        return default

    if isinstance(
        value,
        (list, dict),
    ):
        return value

    if not isinstance(
        value,
        str,
    ):
        return default

    value = value.strip()

    if not value:
        return default

    try:
        parsed = json.loads(
            value
        )

        if isinstance(
            parsed,
            (list, dict),
        ):
            return parsed

        return default

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        return default


def _parse_skills(
    value,
):
    """
    Skills may be stored as:
      - a JSON list
      - a JSON string containing a list
      - comma-separated text
    """

    parsed = _parse_json(
        value,
        None,
    )

    if isinstance(
        parsed,
        list,
    ):
        return [
            str(skill).strip()
            for skill in parsed
            if str(skill).strip()
        ]

    if isinstance(
        value,
        str,
    ):
        return [
            skill.strip()
            for skill in value.split(",")
            if skill.strip()
        ]

    return []


# ============================================================
# GET APPLICANTS FOR A JOB
# ============================================================

@router.get(
    "/jobs/{job_id}/applicants"
)
def get_job_applicants(
    job_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Return every candidate who actually applied to this job.

    Authentication:
        employer / admin

    Authorization:
        Employer can access its own job when employer_id
        exists on job_catalog.
        Admin can access any job.
    """

    session = _require_employer_or_admin(
        authorization
    )

    connection = get_connection()

    try:

        # ----------------------------------------------------
        # Verify job + ownership
        # ----------------------------------------------------

        job = _verify_job_access(
            connection,
            job_id,
            session,
        )

        # ----------------------------------------------------
        # Get applicants
        # ----------------------------------------------------

        rows = connection.execute(
            """
            SELECT
                a.id AS application_id,
                a.candidate_id,
                a.job_id,
                a.resume_id,
                a.resume_version,
                a.status,
                a.created_at,
                a.updated_at,

                c.full_name,
                c.email,
                c.phone,
                c.location,
                c.summary,
                c.skills,
                c.experience,
                c.discoverable,

                r.filename AS resume_filename

            FROM applications a

            LEFT JOIN candidate_profiles c
                ON c.id = a.candidate_id

            LEFT JOIN resumes r
                ON r.id = a.resume_id

            WHERE a.job_id = ?

            ORDER BY
                a.created_at DESC
            """,
            (job_id,),
        ).fetchall()

        applicants = []

        for row in rows:

            applicants.append(
                {
                    "application_id": row[
                        "application_id"
                    ],

                    "candidate_id": row[
                        "candidate_id"
                    ],

                    "job_id": row[
                        "job_id"
                    ],

                    "candidate_name": (
                        row["full_name"]
                        or "Unnamed Candidate"
                    ),

                    "email": (
                        row["email"]
                        or ""
                    ),

                    "phone": (
                        row["phone"]
                        or ""
                    ),

                    "location": (
                        row["location"]
                        or ""
                    ),

                    "summary": (
                        row["summary"]
                        or ""
                    ),

                    "skills": _parse_skills(
                        row["skills"]
                    ),

                    "experience": _parse_json(
                        row["experience"],
                        [],
                    ),

                    "discoverable": bool(
                        row["discoverable"]
                    ),

                    "resume_id": row[
                        "resume_id"
                    ],

                    "resume_filename": (
                        row["resume_filename"]
                        or ""
                    ),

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
            )

        return {
            "status": "success",

            "job": {
                "id": job["id"],

                "title": (
                    job["title"]
                    if "title"
                    in job.keys()
                    else ""
                ),

                "company_name": (
                    job["company_name"]
                    if "company_name"
                    in job.keys()
                    else ""
                ),
            },

            "count": len(
                applicants
            ),

            "applicants": applicants,
        }

    finally:
        connection.close()


# ============================================================
# UPDATE APPLICATION STATUS
# ============================================================

@router.patch(
    "/applications/{application_id}/status"
)
def update_application_status(
    application_id: str,
    status: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Employer hiring-stage update.

    Supported:
        submitted
        under_review
        shortlisted
        interview
        offer
        rejected
        withdrawn
    """

    session = _require_employer_or_admin(
        authorization
    )

    normalized_status = (
        status.strip().lower()
    )

    if (
        normalized_status
        not in ALLOWED_STATUSES
    ):
        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "Invalid application status."
                ),
                "allowed_statuses": sorted(
                    ALLOWED_STATUSES
                ),
            },
        )

    connection = get_connection()

    try:

        # ----------------------------------------------------
        # Get application
        # ----------------------------------------------------

        existing = connection.execute(
            """
            SELECT
                id,
                candidate_id,
                job_id,
                status
            FROM applications
            WHERE id = ?
            """,
            (application_id,),
        ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Application not found.",
            )

        # ----------------------------------------------------
        # Verify employer owns this job
        # ----------------------------------------------------

        _verify_job_access(
            connection,
            existing["job_id"],
            session,
        )

        previous_status = existing[
            "status"
        ]

        # ----------------------------------------------------
        # Update application
        # ----------------------------------------------------

        connection.execute(
            """
            UPDATE applications
            SET
                status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                normalized_status,
                _now(),
                application_id,
            ),
        )

        connection.commit()

        # ----------------------------------------------------
        # Candidate notification
        #
        # This happens after the application update succeeds.
        # ----------------------------------------------------

        notification = (
            create_application_status_notification(
                application_id=application_id,
                new_status=normalized_status,
            )
        )

        return {
            "status": "success",

            "application_id": (
                application_id
            ),

            "candidate_id": existing[
                "candidate_id"
            ],

            "job_id": existing[
                "job_id"
            ],

            "previous_status": (
                previous_status
            ),

            "new_status": (
                normalized_status
            ),

            "notification": notification,
        }

    finally:
        connection.close()


# ============================================================
# GET SINGLE APPLICATION FOR EMPLOYER
# ============================================================

@router.get(
    "/applications/{application_id}"
)
def get_employer_application(
    application_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Return one application.

    Employer:
        Only its own job applications.

    Admin:
        Any application.
    """

    session = _require_employer_or_admin(
        authorization
    )

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT
                a.id AS application_id,
                a.candidate_id,
                a.job_id,
                a.resume_id,
                a.resume_version,
                a.status,
                a.created_at,
                a.updated_at,

                c.full_name,
                c.email,
                c.phone,
                c.location,
                c.summary,
                c.skills,
                c.experience,

                r.filename AS resume_filename,

                j.title AS job_title,
                j.company_name

            FROM applications a

            LEFT JOIN candidate_profiles c
                ON c.id = a.candidate_id

            LEFT JOIN resumes r
                ON r.id = a.resume_id

            LEFT JOIN job_catalog j
                ON j.id = a.job_id

            WHERE a.id = ?
            """,
            (application_id,),
        ).fetchone()

    finally:
        connection.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found.",
        )

    # --------------------------------------------------------
    # Verify job ownership
    # --------------------------------------------------------

    connection = get_connection()

    try:

        _verify_job_access(
            connection,
            row["job_id"],
            session,
        )

    finally:
        connection.close()

    return {
        "status": "success",

        "application": {
            "application_id": row[
                "application_id"
            ],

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

            "candidate_name": (
                row["full_name"]
                or "Unnamed Candidate"
            ),

            "email": (
                row["email"]
                or ""
            ),

            "phone": (
                row["phone"]
                or ""
            ),

            "location": (
                row["location"]
                or ""
            ),

            "summary": (
                row["summary"]
                or ""
            ),

            "skills": _parse_skills(
                row["skills"]
            ),

            "experience": _parse_json(
                row["experience"],
                [],
            ),

            "resume_id": row[
                "resume_id"
            ],

            "resume_filename": (
                row["resume_filename"]
                or ""
            ),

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
        },
    }