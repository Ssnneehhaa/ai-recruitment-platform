from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import uuid


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DB_PATH = DATA_DIR / "recruitment.db"


# ============================================================
# DEMO IDS
# ============================================================

CANDIDATE_ID = "demo-candidate-001"
EMPLOYER_ID = "demo-employer-001"
JOB_ID = "fa852531-e8f6-441c-8740-b05d787857a6"


# ============================================================
# HELPERS
# ============================================================

def now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def main() -> None:

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Import and initialize the complete local schema.
    from app.db.local_db import init_db

    init_db()

    connection = sqlite3.connect(
        DB_PATH
    )

    connection.row_factory = sqlite3.Row

    try:

        current_time = now()

        # ====================================================
        # CANDIDATE PROFILE
        # ====================================================

        candidate_exists = connection.execute(
            """
            SELECT id
            FROM candidate_profiles
            WHERE id = ?
            """,
            (CANDIDATE_ID,),
        ).fetchone()

        if candidate_exists is None:

            connection.execute(
                """
                INSERT INTO candidate_profiles (
                    id,
                    full_name,
                    email,
                    phone,
                    location,
                    summary,
                    skills,
                    education,
                    experience,
                    certifications,
                    projects,
                    linkedin,
                    github,
                    portfolio,
                    discoverable,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    CANDIDATE_ID,
                    "Demo Candidate",
                    "candidate@example.com",
                    "9999999999",
                    "Delhi NCR",
                    (
                        "AI/ML engineer with experience in "
                        "Python, machine learning and generative AI."
                    ),
                    json.dumps([
                        "Python",
                        "Machine Learning",
                        "Generative AI",
                        "RAG",
                        "FastAPI",
                    ]),
                    json.dumps([
                        {
                            "details":
                                "B.Tech Computer Science "
                                "with AI/ML specialization"
                        }
                    ]),
                    json.dumps([
                        {
                            "details":
                                "AI/ML Engineering internship "
                                "experience"
                        }
                    ]),
                    json.dumps([
                        "Python",
                        "Machine Learning",
                    ]),
                    json.dumps([
                        "RAG Chatbot",
                        "AI Recruitment Platform",
                    ]),
                    "",
                    "",
                    "",
                    1,
                    current_time,
                    current_time,
                ),
            )

        # ====================================================
        # JOBS TABLE
        #
        # The older jobs table is used by some existing
        # communication/Reel relationships.
        # ====================================================

        old_job_exists = connection.execute(
            """
            SELECT id
            FROM jobs
            WHERE id = ?
            """,
            (JOB_ID,),
        ).fetchone()

        if old_job_exists is None:

            connection.execute(
                """
                INSERT INTO jobs (
                    id,
                    title,
                    description,
                    location,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    JOB_ID,
                    "Generative AI Engineer",
                    (
                        "Build generative AI applications, "
                        "RAG pipelines, AI agents and production "
                        "LLM workflows."
                    ),
                    "Delhi NCR",
                    current_time,
                    current_time,
                ),
            )

        # ====================================================
        # JOB CATALOG TABLE
        # ====================================================

        # Make sure the newer job_catalog exists.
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

        # Existing databases may have been created before
        # employer_id was introduced.
        columns = connection.execute(
            """
            PRAGMA table_info(job_catalog)
            """
        ).fetchall()

        column_names = {
            row["name"]
            for row in columns
        }

        if "employer_id" not in column_names:

            connection.execute(
                """
                ALTER TABLE job_catalog
                ADD COLUMN employer_id
                TEXT NOT NULL DEFAULT ''
                """
            )

        catalog_exists = connection.execute(
            """
            SELECT id
            FROM job_catalog
            WHERE id = ?
            """,
            (JOB_ID,),
        ).fetchone()

        responsibilities = [
            "Build RAG and retrieval pipelines",
            "Develop GenAI applications and agents",
            "Integrate LLM APIs and vector search",
            "Deploy AI services using Python and FastAPI",
        ]

        requirements = [
            {
                "type": "skill",
                "name": "Python",
                "priority": "must_have",
                "minimum_years": 1,
            },
            {
                "type": "skill",
                "name": "Generative AI",
                "priority": "must_have",
                "minimum_years": 1,
            },
            {
                "type": "skill",
                "name": "RAG",
                "priority": "must_have",
                "minimum_years": 1,
            },
            {
                "type": "skill",
                "name": "FastAPI",
                "priority": "preferred",
                "minimum_years": 0,
            },
        ]

        preferred_requirements = [
            "LangChain",
            "Vector Databases",
            "Docker",
            "Cloud",
        ]

        if catalog_exists is None:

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
                    JOB_ID,
                    "Generative AI Engineer",
                    "AI Tech Solutions",
                    EMPLOYER_ID,
                    "Artificial Intelligence / Machine Learning",
                    "Delhi NCR",
                    "Hybrid",
                    "Full-time",
                    "6-10 LPA",
                    json.dumps(
                        responsibilities
                    ),
                    json.dumps(
                        requirements
                    ),
                    json.dumps(
                        preferred_requirements
                    ),
                    (
                        "We are looking for a Generative AI "
                        "Engineer to build production-ready "
                        "LLM, RAG and AI-agent systems."
                    ),
                    1,
                    current_time,
                    current_time,
                ),
            )

        else:

            # Always repair the owner of the demo job.
            connection.execute(
                """
                UPDATE job_catalog
                SET
                    employer_id = ?,
                    published = 1,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    EMPLOYER_ID,
                    current_time,
                    JOB_ID,
                ),
            )

        # ====================================================
        # DEMO NOTIFICATION
        # ====================================================

        try:

            notification_exists = connection.execute(
                """
                SELECT id
                FROM notifications
                WHERE candidate_id = ?
                LIMIT 1
                """,
                (CANDIDATE_ID,),
            ).fetchone()

            if notification_exists is None:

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
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        CANDIDATE_ID,
                        "job",
                        "Welcome to the AI Recruitment Platform",
                        (
                            "Your demo candidate account is ready. "
                            "Browse jobs and upload a resume to apply."
                        ),
                        JOB_ID,
                        None,
                        current_time,
                    ),
                )

        except Exception:
            # Notification support is optional for seed success.
            pass

        connection.commit()

        # ====================================================
        # VERIFY
        # ====================================================

        candidate = connection.execute(
            """
            SELECT id, email, full_name
            FROM candidate_profiles
            WHERE id = ?
            """,
            (CANDIDATE_ID,),
        ).fetchone()

        job = connection.execute(
            """
            SELECT
                id,
                title,
                company_name,
                employer_id,
                published
            FROM job_catalog
            WHERE id = ?
            """,
            (JOB_ID,),
        ).fetchone()

        print("")
        print("=" * 60)
        print("DEMO DATA READY")
        print("=" * 60)

        print("")
        print("Candidate:")
        print(dict(candidate))

        print("")
        print("Employer:")
        print({
            "id": EMPLOYER_ID,
            "email": "employer@example.com",
        })

        print("")
        print("Admin:")
        print({
            "id": "demo-admin-001",
            "email": "admin@example.com",
        })

        print("")
        print("Job:")
        print(dict(job))

        print("")
        print("Database:")
        print(DB_PATH)

        print("")
        print("=" * 60)
        print("LOGIN CREDENTIALS")
        print("=" * 60)

        print("")
        print("Candidate")
        print("Email: candidate@example.com")
        print("Password: candidate123")

        print("")
        print("Employer")
        print("Email: employer@example.com")
        print("Password: employer123")

        print("")
        print("Admin")
        print("Email: admin@example.com")
        print("Password: admin123")

        print("")
        print("=" * 60)

    finally:
        connection.close()


if __name__ == "__main__":
    main()
