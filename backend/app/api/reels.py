from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    Form,
    Header,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse

from app.api.auth import require_role
from app.db.local_db import get_connection


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/reels",
    tags=["Job Reels"],
)


# ============================================================
# PATHS
# ============================================================

BASE_DIR = (
    Path(__file__)
    .resolve()
    .parents[2]
)

REEL_UPLOAD_DIR = (
    BASE_DIR
    / "uploads"
    / "reels"
)

REEL_UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# CONSTANTS
# ============================================================

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".webm",
    ".m4v",
}

MAX_VIDEO_SIZE = (
    100 * 1024 * 1024
)

EVENT_TYPES = {
    "VIEW",
    "CLICK",
    "APPLY",
}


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


def _require_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {
            "admin",
        },
    )


# ============================================================
# GENERAL HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _validate_video(
    file: UploadFile,
) -> str:

    filename = (
        file.filename
        or "reel.mp4"
    )

    suffix = (
        Path(filename)
        .suffix
        .lower()
    )

    if suffix not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported video format. "
                "Use MP4, MOV, WEBM, or M4V."
            ),
        )

    return suffix


async def _save_video(
    file: UploadFile,
    destination: Path,
) -> int:

    total_size = 0

    try:

        with destination.open(
            "wb"
        ) as output:

            while True:

                chunk = await file.read(
                    1024 * 1024
                )

                if not chunk:
                    break

                total_size += len(
                    chunk
                )

                if (
                    total_size
                    > MAX_VIDEO_SIZE
                ):
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "Maximum Reel video "
                            "size is 100 MB."
                        ),
                    )

                output.write(
                    chunk
                )

    except HTTPException:

        destination.unlink(
            missing_ok=True
        )

        raise

    return total_size


def _serialize_reel(
    row,
) -> dict:

    return {
        "id": row["id"],
        "job_id": row["job_id"],
        "employer_id": row[
            "employer_id"
        ],
        "title": row["title"],
        "description": row[
            "description"
        ],
        "video_path": row[
            "video_path"
        ],
        "video_filename": row[
            "video_filename"
        ],
        "thumbnail_path": row[
            "thumbnail_path"
        ],
        "duration_seconds": row[
            "duration_seconds"
        ],
        "status": row["status"],
        "moderation_status": row[
            "moderation_status"
        ],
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


def _get_reel(
    reel_id: str,
):
    connection = get_connection()

    try:

        return connection.execute(
            """
            SELECT *
            FROM reels
            WHERE id = ?
            """,
            (reel_id,),
        ).fetchone()

    finally:
        connection.close()


def _get_job_owner(
    job_id: str,
):
    """
    Get the employer owner of a marketplace job.

    Existing databases may not have employer_id yet,
    so this safely returns None when unavailable.
    """

    connection = get_connection()

    try:

        try:

            columns = connection.execute(
                """
                PRAGMA table_info(job_catalog)
                """
            ).fetchall()

            names = {
                row["name"]
                for row in columns
            }

            if (
                "employer_id"
                in names
            ):

                row = connection.execute(
                    """
                    SELECT
                        id,
                        employer_id,
                        title,
                        location
                    FROM job_catalog
                    WHERE id = ?
                      AND published = 1
                    """,
                    (job_id,),
                ).fetchone()

                return row

        except Exception:
            pass

        # Fallback to jobs table.
        try:

            row = connection.execute(
                """
                SELECT
                    id,
                    NULL AS employer_id,
                    title,
                    location
                FROM jobs
                WHERE id = ?
                """,
                (job_id,),
            ).fetchone()

            return row

        except Exception:
            return None

    finally:
        connection.close()


def _verify_job(
    job_id: str,
):
    """
    Marketplace jobs are checked first through job_catalog.
    Older jobs table remains a fallback.
    """

    connection = get_connection()

    try:

        try:

            row = connection.execute(
                """
                SELECT
                    id,
                    title,
                    location
                FROM job_catalog
                WHERE id = ?
                  AND published = 1
                """,
                (job_id,),
            ).fetchone()

            if row is not None:
                return row

        except Exception:
            pass

        try:

            return connection.execute(
                """
                SELECT
                    id,
                    title,
                    location
                FROM jobs
                WHERE id = ?
                """,
                (job_id,),
            ).fetchone()

        except Exception:
            return None

    finally:
        connection.close()


def _verify_reel_owner(
    reel_id: str,
    session: dict,
):
    """
    Admin can access all Reels.

    Employers can access Reels belonging to their own
    employer_id.

    For legacy Reels without an employer_id, the job owner
    is checked when possible.
    """

    row = _get_reel(
        reel_id
    )

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Reel not found.",
        )

    if session["role"] == "admin":
        return row

    reel_employer_id = (
        row["employer_id"]
        if "employer_id"
        in row.keys()
        else None
    )

    if (
        reel_employer_id
        and reel_employer_id
        == session["user_id"]
    ):
        return row

    job_owner = _get_job_owner(
        row["job_id"]
    )

    if (
        job_owner is not None
        and "employer_id"
        in job_owner.keys()
    ):
        owner_id = (
            job_owner["employer_id"]
        )

        if (
            owner_id
            and owner_id
            == session["user_id"]
        ):
            return row

    raise HTTPException(
        status_code=403,
        detail=(
            "You do not have access "
            "to this Reel."
        ),
    )


# ============================================================
# MEDIA SERVING
# ============================================================

@router.get("/media")
def get_reel_media(
    path: str,
):

    file_path = Path(
        path
    ).resolve()

    reel_root = (
        REEL_UPLOAD_DIR
        .resolve()
    )

    if (
        reel_root not in file_path.parents
        and file_path != reel_root
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid media path.",
        )

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Reel media not found.",
        )

    if not file_path.is_file():
        raise HTTPException(
            status_code=400,
            detail="Invalid Reel media file.",
        )

    return FileResponse(
        path=file_path
    )


# ============================================================
# CREATE REEL
# ============================================================

@router.post("/create")
async def create_reel(
    job_id: str = Form(...),
    employer_id: str | None = Form(None),
    title: str | None = Form(None),
    description: str | None = Form(None),
    file: UploadFile | None = File(None),
    mock: bool = Form(False),
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_employer_or_admin(
        authorization
    )

    # Always trust authenticated employer ID.
    # Do not trust an employer_id supplied by the client.
    authenticated_employer_id = (
        session["user_id"]
        if session["role"]
        == "employer"
        else (
            employer_id
            or ""
        )
    )

    job = _verify_job(
        job_id
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    # --------------------------------------------------------
    # Check job ownership when possible
    # --------------------------------------------------------

    if session["role"] == "employer":

        job_owner = _get_job_owner(
            job_id
        )

        if (
            job_owner is not None
            and "employer_id"
            in job_owner.keys()
        ):

            owner_id = (
                job_owner["employer_id"]
            )

            if (
                owner_id
                and owner_id
                != session["user_id"]
            ):
                raise HTTPException(
                    status_code=403,
                    detail=(
                        "You cannot create a Reel "
                        "for another employer's job."
                    ),
                )

    # --------------------------------------------------------
    # Mock Reel
    # --------------------------------------------------------

    if mock and file is None:

        reel_id = str(
            uuid.uuid4()
        )

        mock_filename = (
            f"{reel_id}.mock.mp4"
        )

        destination = (
            REEL_UPLOAD_DIR
            / mock_filename
        )

        destination.write_bytes(
            b"MOCK_REEL_FOR_DEVELOPMENT"
        )

        now = _now()

        connection = get_connection()

        try:

            connection.execute(
                """
                INSERT INTO reels (
                    id,
                    job_id,
                    employer_id,
                    title,
                    description,
                    video_path,
                    video_filename,
                    thumbnail_path,
                    duration_seconds,
                    status,
                    moderation_status,
                    published,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    reel_id,
                    job_id,
                    authenticated_employer_id,
                    title or job["title"],
                    description or "",
                    str(destination),
                    "mock_reel.mp4",
                    None,
                    3.0,
                    "processing",
                    "pending",
                    0,
                    now,
                    now,
                ),
            )

            connection.commit()

            row = connection.execute(
                """
                SELECT *
                FROM reels
                WHERE id = ?
                """,
                (reel_id,),
            ).fetchone()

        finally:
            connection.close()

        return {
            "status": "success",
            "message": (
                "Mock Job Reel created "
                "for development testing."
            ),
            "reel": _serialize_reel(
                row
            ),
        }

    # --------------------------------------------------------
    # Real video
    # --------------------------------------------------------

    if file is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Upload a video file or "
                "set mock=true for development testing."
            ),
        )

    suffix = _validate_video(
        file
    )

    reel_id = str(
        uuid.uuid4()
    )

    original_filename = (
        file.filename
        or f"reel{suffix}"
    )

    destination = (
        REEL_UPLOAD_DIR
        / f"{reel_id}{suffix}"
    )

    await _save_video(
        file,
        destination,
    )

    now = _now()

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO reels (
                id,
                job_id,
                employer_id,
                title,
                description,
                video_path,
                video_filename,
                thumbnail_path,
                duration_seconds,
                status,
                moderation_status,
                published,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?
            )
            """,
            (
                reel_id,
                job_id,
                authenticated_employer_id,
                title or job["title"],
                description or "",
                str(destination),
                original_filename,
                None,
                None,
                "processing",
                "pending",
                0,
                now,
                now,
            ),
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT *
            FROM reels
            WHERE id = ?
            """,
            (reel_id,),
        ).fetchone()

    finally:
        connection.close()

    return {
        "status": "success",
        "message": (
            "Job Reel uploaded successfully."
        ),
        "reel": _serialize_reel(
            row
        ),
    }


# ============================================================
# CANDIDATE FEED
# ============================================================

@router.get("/feed")
def get_reel_feed(
    candidate_id: str | None = None,
    limit: int = 20,
):

    limit = max(
        1,
        min(
            limit,
            100,
        ),
    )

    connection = get_connection()

    try:

        try:

            rows = connection.execute(
                """
                SELECT
                    r.*,
                    j.title AS job_title,
                    j.location AS job_location
                FROM reels r
                JOIN job_catalog j
                    ON j.id = r.job_id
                WHERE r.published = 1
                  AND r.status = 'ready'
                  AND r.moderation_status = 'approved'
                  AND j.published = 1
                ORDER BY r.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        except Exception:

            rows = connection.execute(
                """
                SELECT
                    r.*,
                    j.title AS job_title,
                    j.location AS job_location
                FROM reels r
                JOIN jobs j
                    ON j.id = r.job_id
                WHERE r.published = 1
                  AND r.status = 'ready'
                  AND r.moderation_status = 'approved'
                ORDER BY r.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    finally:
        connection.close()

    reels = []

    for row in rows:

        item = _serialize_reel(
            row
        )

        item["job_title"] = row[
            "job_title"
        ]

        item["job_location"] = row[
            "job_location"
        ]

        reels.append(
            item
        )

    return {
        "status": "success",
        "candidate_id": candidate_id,
        "count": len(reels),
        "reels": reels,
    }


# ============================================================
# JOB REELS
# ============================================================

@router.get(
    "/job/{job_id}"
)
def get_job_reels(
    job_id: str,
    published_only: bool = False,
    authorization: str | None = Header(
        default=None,
    ),
):

    # Published-only view can be public.
    # Full employer management view requires auth.

    job = _verify_job(
        job_id
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    if not published_only:

        session = _require_employer_or_admin(
            authorization
        )

        if session["role"] == "employer":

            job_owner = _get_job_owner(
                job_id
            )

            if (
                job_owner is not None
                and "employer_id"
                in job_owner.keys()
            ):

                owner_id = (
                    job_owner["employer_id"]
                )

                if (
                    owner_id
                    and owner_id
                    != session["user_id"]
                ):
                    raise HTTPException(
                        status_code=403,
                        detail=(
                            "You do not have access "
                            "to this job's Reels."
                        ),
                    )

    connection = get_connection()

    try:

        if published_only:

            rows = connection.execute(
                """
                SELECT *
                FROM reels
                WHERE job_id = ?
                  AND published = 1
                ORDER BY created_at DESC
                """,
                (job_id,),
            ).fetchall()

        else:

            rows = connection.execute(
                """
                SELECT *
                FROM reels
                WHERE job_id = ?
                ORDER BY created_at DESC
                """,
                (job_id,),
            ).fetchall()

    finally:
        connection.close()

    return {
        "status": "success",
        "job_id": job_id,
        "count": len(rows),
        "reels": [
            _serialize_reel(
                row
            )
            for row in rows
        ],
    }


# ============================================================
# PROCESS REEL
# ============================================================

@router.post(
    "/{reel_id}/process"
)
def process_reel(
    reel_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_employer_or_admin(
        authorization
    )

    row = _verify_reel_owner(
        reel_id,
        session,
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE reels
            SET
                status = ?,
                moderation_status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                "ready",
                "approved",
                _now(),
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

    finally:
        connection.close()

    return {
        "status": "success",
        "message": (
            "Reel processed and approved."
        ),
        "reel": _serialize_reel(
            updated
        ),
    }


# ============================================================
# PUBLISH
# ============================================================

@router.post(
    "/{reel_id}/publish"
)
def publish_reel(
    reel_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_employer_or_admin(
        authorization
    )

    row = _verify_reel_owner(
        reel_id,
        session,
    )

    if row["status"] != "ready":
        raise HTTPException(
            status_code=400,
            detail=(
                "Reel must be processed "
                "before publishing."
            ),
        )

    if (
        row["moderation_status"]
        != "approved"
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Reel must be approved "
                "before publishing."
            ),
        )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE reels
            SET
                published = 1,
                updated_at = ?
            WHERE id = ?
            """,
            (
                _now(),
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

    finally:
        connection.close()

    return {
        "status": "success",
        "message": (
            "Reel published successfully."
        ),
        "reel": _serialize_reel(
            updated
        ),
    }


# ============================================================
# UNPUBLISH
# ============================================================

@router.post(
    "/{reel_id}/unpublish"
)
def unpublish_reel(
    reel_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_employer_or_admin(
        authorization
    )

    _verify_reel_owner(
        reel_id,
        session,
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE reels
            SET
                published = 0,
                updated_at = ?
            WHERE id = ?
            """,
            (
                _now(),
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

    finally:
        connection.close()

    return {
        "status": "success",
        "message": "Reel unpublished.",
        "reel": _serialize_reel(
            updated
        ),
    }


# ============================================================
# SINGLE REEL
# ============================================================

@router.get(
    "/{reel_id}"
)
def get_reel(
    reel_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    row = _get_reel(
        reel_id
    )

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Reel not found.",
        )

    # Publicly expose published approved Reels.
    if (
        bool(row["published"])
        and row["status"] == "ready"
        and row["moderation_status"]
        == "approved"
    ):
        return {
            "status": "success",
            "reel": _serialize_reel(
                row
            ),
        }

    # Draft/non-public Reels require employer/admin.
    session = _require_employer_or_admin(
        authorization
    )

    _verify_reel_owner(
        reel_id,
        session,
    )

    return {
        "status": "success",
        "reel": _serialize_reel(
            row
        ),
    }


# ============================================================
# REEL EVENTS
# ============================================================

@router.post(
    "/{reel_id}/events"
)
def create_reel_event(
    reel_id: str,
    event_type: str,
    candidate_id: str | None = None,
    metadata: str | None = None,
    authorization: str | None = Header(
        default=None,
    ),
):

    event_type = (
        event_type
        .strip()
        .upper()
    )

    if event_type not in EVENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid event_type. "
                "Use VIEW, CLICK, or APPLY."
            ),
        )

    row = _get_reel(
        reel_id
    )

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Reel not found.",
        )

    # Candidate event tracking is allowed only with a
    # candidate/admin token.
    if candidate_id:

        session = _require_candidate_or_admin(
            authorization
        )

        if (
            session["role"]
            == "candidate"
            and session["user_id"]
            != candidate_id
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "You can only create events "
                    "for your own candidate account."
                ),
            )

    metadata_value = None

    if metadata:

        try:

            metadata_value = json.dumps(
                json.loads(
                    metadata
                )
            )

        except json.JSONDecodeError:

            raise HTTPException(
                status_code=400,
                detail=(
                    "metadata must be valid JSON."
                ),
            )

    event_id = str(
        uuid.uuid4()
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO reel_events (
                id,
                reel_id,
                candidate_id,
                event_type,
                created_at,
                metadata
            )
            VALUES (
                ?, ?, ?, ?, ?, ?
            )
            """,
            (
                event_id,
                reel_id,
                candidate_id,
                event_type,
                _now(),
                metadata_value,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "event": {
            "id": event_id,
            "reel_id": reel_id,
            "candidate_id": candidate_id,
            "event_type": event_type,
        },
    }


# ============================================================
# ANALYTICS
# ============================================================

@router.get(
    "/{reel_id}/analytics"
)
def get_reel_analytics(
    reel_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_employer_or_admin(
        authorization
    )

    _verify_reel_owner(
        reel_id,
        session,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                event_type,
                COUNT(*) AS count
            FROM reel_events
            WHERE reel_id = ?
            GROUP BY event_type
            """,
            (reel_id,),
        ).fetchall()

    finally:
        connection.close()

    analytics = {
        "views": 0,
        "clicks": 0,
        "applications": 0,
    }

    for row in rows:

        if (
            row["event_type"]
            == "VIEW"
        ):
            analytics[
                "views"
            ] = row["count"]

        elif (
            row["event_type"]
            == "CLICK"
        ):
            analytics[
                "clicks"
            ] = row["count"]

        elif (
            row["event_type"]
            == "APPLY"
        ):
            analytics[
                "applications"
            ] = row["count"]

    return {
        "status": "success",
        "reel_id": reel_id,
        "analytics": analytics,
    }