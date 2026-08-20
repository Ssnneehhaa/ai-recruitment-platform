from __future__ import annotations

import json
from datetime import datetime, timezone

from app.db.local_db import get_connection
from app.services.autofill import extract_candidate_info
from app.services.candidate_mapper import (
    map_extracted_candidate,
)
from app.services.parser import parse_document


PARSER_VERSION = "local-parser-v1"
EMBEDDING_MODEL_VERSION = "Qwen3-Embedding-0.6B"
SCHEMA_VERSION = 1


def now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def main():
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                candidate_id,
                file_path,
                filename,
                domain,
                visibility
            FROM resumes
            WHERE parsed_text IS NULL
               OR parsed_data IS NULL
            ORDER BY version
            """
        ).fetchall()

    finally:
        connection.close()

    if not rows:
        print("No resumes require backfilling.")
        return

    print(
        f"Found {len(rows)} resume(s) to backfill."
    )

    for row in rows:

        resume_id = row["id"]
        file_path = row["file_path"]

        print()
        print(
            f"Processing: {row['filename']}"
        )
        print(
            f"Resume ID: {resume_id}"
        )

        parsed = parse_document(
            file_path,
            file_path[
                file_path.rfind(".")
            :].lower(),
        )

        resume_text = (
            parsed.get("text", "")
            .strip()
        )

        if not resume_text:
            print(
                "SKIPPED: no text could be extracted."
            )
            continue

        extracted = (
            extract_candidate_info(
                resume_text
            )
        )

        mapped = (
            map_extracted_candidate(
                extracted
            )
        )

        parsed_profile = (
            mapped.model_dump(
                mode="json"
            )
        )

        domain = (
            row["domain"]
            or "General"
        )

        visibility = (
            row["visibility"]
            or "visible"
        )

        updated_at = now()

        connection = get_connection()

        try:
            connection.execute(
                """
                UPDATE resumes
                SET
                    parsed_text = ?,
                    parsed_data = ?,
                    domain = ?,
                    visibility = ?,
                    schema_version = ?,
                    parser_version = ?,
                    embedding_model_version = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    resume_text,
                    json.dumps(
                        parsed_profile
                    ),
                    domain,
                    visibility,
                    SCHEMA_VERSION,
                    PARSER_VERSION,
                    EMBEDDING_MODEL_VERSION,
                    updated_at,
                    resume_id,
                ),
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        print(
            "SUCCESS:"
        )
        print(
            f"  parsed_text: {len(resume_text)} characters"
        )
        print(
            f"  parsed_data: {len(json.dumps(parsed_profile))} characters"
        )
        print(
            f"  domain: {domain}"
        )
        print(
            f"  visibility: {visibility}"
        )
        print(
            f"  parser_version: {PARSER_VERSION}"
        )
        print(
            f"  embedding_model: {EMBEDDING_MODEL_VERSION}"
        )


if __name__ == "__main__":
    main()