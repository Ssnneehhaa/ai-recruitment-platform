from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
)
from pydantic import BaseModel, Field

from app.api.auth import require_role
from app.db.local_db import get_connection


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


# ============================================================
# JOB STORAGE
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _ensure_jobs_table() -> None:
    """
    Separate local job catalog.

    The existing application already uses job_catalog,
    so we preserve that structure.

    employer_id is added for ownership of newly-created jobs.
    """

    connection = get_connection()

    try:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS job_catalog (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                employer_id TEXT NOT NULL DEFAULT '',
                domain TEXT,
                location TEXT NOT NULL DEFAULT '',
                work_mode TEXT,
                employment_type TEXT,
                salary TEXT,
                responsibilities TEXT NOT NULL DEFAULT '[]',
                requirements TEXT NOT NULL DEFAULT '[]',
                preferred_requirements TEXT NOT NULL DEFAULT '[]',
                description TEXT NOT NULL DEFAULT '',
                published INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # ----------------------------------------------------
        # Safe migration for existing databases
        # ----------------------------------------------------

        columns = connection.execute(
            """
            PRAGMA table_info(job_catalog)
            """
        ).fetchall()

        existing_columns = {
            row["name"]
            for row in columns
        }

        if "employer_id" not in existing_columns:

            connection.execute(
                """
                ALTER TABLE job_catalog
                ADD COLUMN employer_id
                TEXT NOT NULL DEFAULT ''
                """
            )

        # ----------------------------------------------------
        # Helpful indexes
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_job_catalog_employer
            ON job_catalog(employer_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_job_catalog_published
            ON job_catalog(published)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_job_catalog_created
            ON job_catalog(created_at)
            """
        )

        connection.commit()

    finally:
        connection.close()


_ensure_jobs_table()


# ============================================================
# REQUEST MODEL
# ============================================================

class CreateJobRequest(BaseModel):
    title: str

    company_name: str = ""

    domain: str | None = None

    location: str = ""

    work_mode: str | None = None

    employment_type: str | None = None

    salary: str | None = None

    responsibilities: list[str] = Field(
        default_factory=list
    )

    requirements: list[dict] = Field(
        default_factory=list
    )

    preferred_requirements: list[str] = Field(
        default_factory=list
    )

    description: str = ""


# ============================================================
# AUTH HELPERS
# ============================================================

def _require_employer_or_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {
            "employer",
            "admin",
        },
    )


# ============================================================
# JOB SERIALIZER
# ============================================================

def _row_to_job(row) -> dict:
    return {
        "id": row["id"],

        "title": row["title"],

        "company_name": (
            row["company_name"]
            or ""
        ),

        "employer_id": (
            row["employer_id"]
            if "employer_id"
            in row.keys()
            else ""
        ),

        "domain": row["domain"],

        "location": (
            row["location"]
            or ""
        ),

        "work_mode": row[
            "work_mode"
        ],

        "employment_type": row[
            "employment_type"
        ],

        "salary": row[
            "salary"
        ],

        "responsibilities": json.loads(
            row["responsibilities"]
            or "[]"
        ),

        "requirements": json.loads(
            row["requirements"]
            or "[]"
        ),

        "preferred_requirements": json.loads(
            row["preferred_requirements"]
            or "[]"
        ),

        "description": (
            row["description"]
            or ""
        ),

        "published": bool(
            row["published"]
        ),

        "created_at": row[
            "created_at"
        ],

        "updated_at": row[
            "updated_at"
        ],
    }


# ============================================================
# CREATE JOB
# ============================================================

@router.post("")
def create_job(
    request: CreateJobRequest,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Create a new job.

    Only employers and admins can create jobs.

    employer_id comes from the authenticated user rather
    than from the request body.
    """

    session = _require_employer_or_admin(
        authorization
    )

    job_id = str(
        uuid.uuid4()
    )

    now = _now()

    # Admin-created jobs have no specific employer owner
    # unless admin is acting on behalf of an employer.
    employer_id = (
        session["user_id"]
        if session["role"]
        == "employer"
        else ""
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO job_catalog (
                id,
                title,
                company_name,
                employer_id,
                domain,
                location,
                work_mode,
                employment_type,
                salary,
                responsibilities,
                requirements,
                preferred_requirements,
                description,
                published,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                job_id,

                request.title,

                request.company_name,

                employer_id,

                request.domain,

                request.location,

                request.work_mode,

                request.employment_type,

                request.salary,

                json.dumps(
                    request.responsibilities
                ),

                json.dumps(
                    request.requirements
                ),

                json.dumps(
                    request.preferred_requirements
                ),

                request.description,

                1,

                now,

                now,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",

        "job_id": job_id,

        "employer_id": employer_id,

        "published": True,
    }


# ============================================================
# LIST PUBLISHED JOBS
# ============================================================

@router.get("")
def list_jobs():
    """
    Public job marketplace.

    Candidates do not need authentication merely to browse
    published jobs.
    """

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM job_catalog
            WHERE published = 1
            ORDER BY created_at DESC
            """
        )

        rows = cursor.fetchall()

    finally:
        connection.close()

    return {
        "status": "success",

        "count": len(rows),

        "jobs": [
            _row_to_job(row)
            for row in rows
        ],
    }


# ============================================================
# GET SINGLE JOB
# ============================================================

@router.get(
    "/{job_id}"
)
def get_job(
    job_id: str,
):
    """
    Public published job details.
    """

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM job_catalog
            WHERE id = ?
              AND published = 1
            """,
            (job_id,),
        )

        row = cursor.fetchone()

    finally:
        connection.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    return _row_to_job(
        row
    )