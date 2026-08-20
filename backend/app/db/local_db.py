from __future__ import annotations

import sqlite3
from pathlib import Path


# ============================================================
# DATABASE LOCATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data"

DB_PATH = DATA_DIR / "recruitment.db"


# ============================================================
# INITIALIZATION
# ============================================================

def init_db() -> None:
    """
    Initialize the local SQLite database.

    The application currently uses standard sqlite3.
    """

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with sqlite3.connect(DB_PATH) as db:

        # ====================================================
        # CANDIDATES
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_profiles (
                id TEXT PRIMARY KEY,
                full_name TEXT,
                email TEXT,
                phone TEXT,
                location TEXT,
                summary TEXT,
                skills TEXT,
                education TEXT,
                experience TEXT,
                certifications TEXT,
                projects TEXT,
                linkedin TEXT,
                github TEXT,
                portfolio TEXT,
                discoverable INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # ====================================================
        # RESUMES
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                document_type TEXT NOT NULL,
                version INTEGER DEFAULT 1,
                active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY(candidate_id)
                    REFERENCES candidate_profiles(id)
            )
            """
        )

        # ====================================================
        # JOBS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                location TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # ====================================================
        # APPLICATIONS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                resume_id TEXT,
                status TEXT NOT NULL DEFAULT 'submitted',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # ====================================================
        # RANKING RUNS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS ranking_runs (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )

        # ====================================================
        # RANKING RESULTS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS ranking_results (
                id TEXT PRIMARY KEY,
                ranking_run_id TEXT NOT NULL,
                candidate_id TEXT NOT NULL,
                resume_id TEXT,
                score REAL NOT NULL,
                rank INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # ====================================================
        # JOB REELS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS reels (
                id TEXT PRIMARY KEY,

                job_id TEXT NOT NULL,

                employer_id TEXT,

                title TEXT,

                description TEXT,

                video_path TEXT NOT NULL,

                video_filename TEXT NOT NULL,

                thumbnail_path TEXT,

                duration_seconds REAL,

                status TEXT NOT NULL
                    DEFAULT 'processing',

                moderation_status TEXT NOT NULL
                    DEFAULT 'pending',

                published INTEGER NOT NULL
                    DEFAULT 0,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                FOREIGN KEY(job_id)
                    REFERENCES jobs(id)
            )
            """
        )

        # ====================================================
        # REEL EVENTS / ANALYTICS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS reel_events (
                id TEXT PRIMARY KEY,

                reel_id TEXT NOT NULL,

                candidate_id TEXT,

                event_type TEXT NOT NULL,

                created_at TEXT NOT NULL,

                metadata TEXT,

                FOREIGN KEY(reel_id)
                    REFERENCES reels(id)
            )
            """
        )

        # ====================================================
        # COMMUNICATION HUB
        # CONVERSATIONS
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,

                candidate_id TEXT NOT NULL,

                employer_id TEXT NOT NULL,

                job_id TEXT,

                application_id TEXT,

                status TEXT NOT NULL
                    DEFAULT 'active',

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                FOREIGN KEY(candidate_id)
                    REFERENCES candidate_profiles(id),

                FOREIGN KEY(job_id)
                    REFERENCES jobs(id),

                FOREIGN KEY(application_id)
                    REFERENCES applications(id)
            )
            """
        )

        # ====================================================
        # COMMUNICATION HUB
        # MESSAGES
        # ====================================================

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,

                conversation_id TEXT NOT NULL,

                sender_type TEXT NOT NULL,

                sender_id TEXT NOT NULL,

                message TEXT NOT NULL,

                read INTEGER NOT NULL
                    DEFAULT 0,

                created_at TEXT NOT NULL,

                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
            )
            """
        )

        # ====================================================
        # REEL INDEXES
        # ====================================================

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_reels_job_id
            ON reels(job_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_reels_published
            ON reels(published)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_reel_events_reel_id
            ON reel_events(reel_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_reel_events_candidate_id
            ON reel_events(candidate_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_reel_events_type
            ON reel_events(event_type)
            """
        )

        # ====================================================
        # COMMUNICATION INDEXES
        # ====================================================

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_conversations_candidate
            ON conversations(candidate_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_conversations_employer
            ON conversations(employer_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_conversations_job
            ON conversations(job_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_conversations_application
            ON conversations(application_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_conversations_updated
            ON conversations(updated_at)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_messages_conversation
            ON messages(conversation_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_messages_sender
            ON messages(sender_id)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_messages_read
            ON messages(read)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_messages_created
            ON messages(created_at)
            """
        )

        db.commit()


# ============================================================
# CONNECTION
# ============================================================

def get_connection() -> sqlite3.Connection:
    """
    Return a standard SQLite connection with Row access.
    """

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DB_PATH
    )

    connection.row_factory = (
        sqlite3.Row
    )

    return connection