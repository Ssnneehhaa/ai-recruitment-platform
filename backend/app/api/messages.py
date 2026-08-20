from __future__ import annotations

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
    prefix="/messages",
    tags=["Communication"],
)


# ============================================================
# HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _get_conversation(
    conversation_id: str,
):
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

    finally:
        connection.close()


def _get_message(
    message_id: str,
):
    connection = get_connection()

    try:
        return connection.execute(
            """
            SELECT *
            FROM messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()

    finally:
        connection.close()


# ============================================================
# AUTH HELPERS
# ============================================================

def _require_participant(
    authorization: str | None,
):
    """
    Only candidates, employers and admins can use the
    communication system.
    """

    return require_role(
        authorization,
        {
            "candidate",
            "employer",
            "admin",
        },
    )


def _verify_conversation_access(
    conversation,
    session: dict,
):
    """
    Verify that the authenticated user belongs to the
    requested conversation.

    Admins can access any conversation.
    """

    if session["role"] == "admin":
        return

    if session["role"] == "candidate":

        if (
            conversation["candidate_id"]
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "You do not have access "
                    "to this conversation."
                ),
            )

        return

    if session["role"] == "employer":

        if (
            conversation["employer_id"]
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "You do not have access "
                    "to this conversation."
                ),
            )

        return


# ============================================================
# REQUEST MODELS
# ============================================================

class CreateConversationRequest(BaseModel):
    candidate_id: str
    employer_id: str
    job_id: str | None = None
    application_id: str | None = None


class SendMessageRequest(BaseModel):
    sender_type: str = Field(
        ...,
        description="candidate or employer",
    )

    sender_id: str

    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
    )


# ============================================================
# CREATE CONVERSATION
# ============================================================

@router.post("/conversations")
def create_conversation(
    request: CreateConversationRequest,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Create or reuse a candidate/employer conversation.

    The authenticated user's role and ID are authoritative.
    The client cannot create a conversation pretending to
    be another candidate/employer.
    """

    session = _require_participant(
        authorization
    )

    # --------------------------------------------------------
    # Determine who is initiating
    # --------------------------------------------------------

    if session["role"] == "candidate":

        if (
            request.candidate_id
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "Candidate ID does not match "
                    "the authenticated user."
                ),
            )

    elif session["role"] == "employer":

        if (
            request.employer_id
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "Employer ID does not match "
                    "the authenticated user."
                ),
            )

    elif session["role"] != "admin":

        raise HTTPException(
            status_code=403,
            detail=(
                "Only candidates, employers "
                "and admins can create conversations."
            ),
        )

    connection = get_connection()

    try:

        # ----------------------------------------------------
        # Verify candidate exists
        # ----------------------------------------------------

        candidate = connection.execute(
            """
            SELECT id
            FROM candidate_profiles
            WHERE id = ?
            """,
            (
                request.candidate_id,
            ),
        ).fetchone()

        if candidate is None:
            raise HTTPException(
                status_code=404,
                detail="Candidate not found.",
            )

        # ----------------------------------------------------
        # Reuse active conversation
        # ----------------------------------------------------

        existing = connection.execute(
            """
            SELECT *
            FROM conversations
            WHERE candidate_id = ?
              AND employer_id = ?
              AND (
                    job_id = ?
                    OR (
                        job_id IS NULL
                        AND ? IS NULL
                    )
                  )
              AND status = 'active'
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (
                request.candidate_id,
                request.employer_id,
                request.job_id,
                request.job_id,
            ),
        ).fetchone()

        if existing is not None:

            _verify_conversation_access(
                existing,
                session,
            )

            return {
                "status": "success",
                "created": False,
                "conversation": dict(
                    existing
                ),
            }

        # ----------------------------------------------------
        # Create new conversation
        # ----------------------------------------------------

        conversation_id = str(
            uuid.uuid4()
        )

        now = _now()

        connection.execute(
            """
            INSERT INTO conversations (
                id,
                candidate_id,
                employer_id,
                job_id,
                application_id,
                status,
                created_at,
                updated_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                conversation_id,
                request.candidate_id,
                request.employer_id,
                request.job_id,
                request.application_id,
                "active",
                now,
                now,
            ),
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT *
            FROM conversations
            WHERE id = ?
            """,
            (
                conversation_id,
            ),
        ).fetchone()

        return {
            "status": "success",
            "created": True,
            "conversation": dict(
                row
            ),
        }

    finally:
        connection.close()


# ============================================================
# LIST CONVERSATIONS
# ============================================================

@router.get("/conversations")
def list_conversations(
    user_type: str,
    user_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Return conversations belonging to the authenticated user.

    user_type/user_id remain accepted for frontend compatibility,
    but they are validated against the authenticated session.
    """

    session = _require_participant(
        authorization
    )

    normalized_type = (
        user_type
        .strip()
        .lower()
    )

    if normalized_type not in {
        "candidate",
        "employer",
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "user_type must be "
                "'candidate' or 'employer'."
            ),
        )

    if session["role"] != "admin":

        if (
            normalized_type
            != session["role"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "user_type does not match "
                    "the authenticated user."
                ),
            )

        if (
            user_id
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "user_id does not match "
                    "the authenticated user."
                ),
            )

    connection = get_connection()

    try:

        if normalized_type == "candidate":

            rows = connection.execute(
                """
                SELECT *
                FROM conversations
                WHERE candidate_id = ?
                ORDER BY updated_at DESC
                """,
                (user_id,),
            ).fetchall()

        else:

            rows = connection.execute(
                """
                SELECT *
                FROM conversations
                WHERE employer_id = ?
                ORDER BY updated_at DESC
                """,
                (user_id,),
            ).fetchall()

        conversations = []

        for row in rows:

            conversation = dict(
                row
            )

            # ------------------------------------------------
            # Last message
            # ------------------------------------------------

            last_message = (
                connection.execute(
                    """
                    SELECT *
                    FROM messages
                    WHERE conversation_id = ?
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (
                        row["id"],
                    ),
                ).fetchone()
            )

            conversation[
                "last_message"
            ] = (
                dict(last_message)
                if last_message
                else None
            )

            # ------------------------------------------------
            # Unread count
            # ------------------------------------------------

            unread_row = (
                connection.execute(
                    """
                    SELECT COUNT(*) AS count
                    FROM messages
                    WHERE conversation_id = ?
                      AND read = 0
                      AND sender_type != ?
                    """,
                    (
                        row["id"],
                        normalized_type,
                    ),
                ).fetchone()
            )

            conversation[
                "unread_count"
            ] = unread_row[
                "count"
            ]

            conversations.append(
                conversation
            )

        return {
            "status": "success",
            "user_type": normalized_type,
            "user_id": user_id,
            "count": len(
                conversations
            ),
            "conversations": conversations,
        }

    finally:
        connection.close()


# ============================================================
# GET CONVERSATION + MESSAGES
# ============================================================

@router.get(
    "/conversations/{conversation_id}"
)
def get_conversation(
    conversation_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_participant(
        authorization
    )

    conversation = _get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    _verify_conversation_access(
        conversation,
        session,
    )

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT *
            FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC
            """,
            (
                conversation_id,
            ),
        ).fetchall()

        return {
            "status": "success",
            "conversation": dict(
                conversation
            ),
            "messages": [
                dict(row)
                for row in rows
            ],
        }

    finally:
        connection.close()


# ============================================================
# SEND MESSAGE
# ============================================================

@router.post(
    "/conversations/{conversation_id}/messages"
)
def send_message(
    conversation_id: str,
    request: SendMessageRequest,
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Send a message as the authenticated candidate/employer.
    The sender_id from the client is validated against the
    authenticated user.
    """

    session = _require_participant(
        authorization
    )

    conversation = _get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    _verify_conversation_access(
        conversation,
        session,
    )

    sender_type = (
        request.sender_type
        .strip()
        .lower()
    )

    if sender_type not in {
        "candidate",
        "employer",
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "sender_type must be "
                "'candidate' or 'employer'."
            ),
        )

    # --------------------------------------------------------
    # Admin cannot impersonate a participant through the
    # normal message endpoint.
    # --------------------------------------------------------

    if session["role"] == "admin":

        if (
            request.sender_id
            not in {
                conversation[
                    "candidate_id"
                ],
                conversation[
                    "employer_id"
                ],
            }
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "Sender is not a participant "
                    "in this conversation."
                ),
            )

    else:

        if (
            sender_type
            != session["role"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "sender_type does not match "
                    "the authenticated user."
                ),
            )

        if (
            request.sender_id
            != session["user_id"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "sender_id does not match "
                    "the authenticated user."
                ),
            )

    # --------------------------------------------------------
    # Additional participant validation
    # --------------------------------------------------------

    if (
        sender_type == "candidate"
        and request.sender_id
        != conversation[
            "candidate_id"
        ]
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Candidate is not part "
                "of this conversation."
            ),
        )

    if (
        sender_type == "employer"
        and request.sender_id
        != conversation[
            "employer_id"
        ]
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Employer is not part "
                "of this conversation."
            ),
        )

    message_text = (
        request.message.strip()
    )

    if not message_text:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    if conversation["status"] == "closed":
        raise HTTPException(
            status_code=400,
            detail=(
                "This conversation is closed."
            ),
        )

    message_id = str(
        uuid.uuid4()
    )

    now = _now()

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO messages (
                id,
                conversation_id,
                sender_type,
                sender_id,
                message,
                read,
                created_at
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                message_id,
                conversation_id,
                sender_type,
                request.sender_id,
                message_text,
                0,
                now,
            ),
        )

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (
                now,
                conversation_id,
            ),
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT *
            FROM messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()

        return {
            "status": "success",
            "message": dict(
                row
            ),
        }

    finally:
        connection.close()


# ============================================================
# MARK MESSAGE AS READ
# ============================================================

@router.patch(
    "/messages/{message_id}/read"
)
def mark_message_read(
    message_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_participant(
        authorization
    )

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT
                m.*,
                c.candidate_id,
                c.employer_id
            FROM messages m
            JOIN conversations c
                ON c.id = m.conversation_id
            WHERE m.id = ?
            """,
            (message_id,),
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Message not found.",
            )

        conversation = {
            "candidate_id": row[
                "candidate_id"
            ],
            "employer_id": row[
                "employer_id"
            ],
        }

        _verify_conversation_access(
            conversation,
            session,
        )

        # A user should only mark the opposite side's
        # message as read.
        if session["role"] == "candidate":
            expected_sender = "employer"

        elif session["role"] == "employer":
            expected_sender = "candidate"

        else:
            expected_sender = None

        if (
            expected_sender is not None
            and row["sender_type"]
            != expected_sender
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "You can only mark the "
                    "other participant's message as read."
                ),
            )

        connection.execute(
            """
            UPDATE messages
            SET read = 1
            WHERE id = ?
            """,
            (message_id,),
        )

        connection.commit()

        updated = connection.execute(
            """
            SELECT *
            FROM messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()

        return {
            "status": "success",
            "message": dict(
                updated
            ),
        }

    finally:
        connection.close()


# ============================================================
# MARK ENTIRE CONVERSATION AS READ
# ============================================================

@router.patch(
    "/conversations/{conversation_id}/read"
)
def mark_conversation_read(
    conversation_id: str,
    user_type: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_participant(
        authorization
    )

    conversation = _get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    _verify_conversation_access(
        conversation,
        session,
    )

    normalized_type = (
        user_type
        .strip()
        .lower()
    )

    if normalized_type not in {
        "candidate",
        "employer",
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "user_type must be "
                "'candidate' or 'employer'."
            ),
        )

    if session["role"] != "admin":

        if (
            normalized_type
            != session["role"]
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    "user_type does not match "
                    "the authenticated user."
                ),
            )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE messages
            SET read = 1
            WHERE conversation_id = ?
              AND read = 0
              AND sender_type != ?
            """,
            (
                conversation_id,
                normalized_type,
            ),
        )

        connection.commit()

        return {
            "status": "success",
            "conversation_id": conversation_id,
            "user_type": normalized_type,
        }

    finally:
        connection.close()


# ============================================================
# CLOSE CONVERSATION
# ============================================================

@router.patch(
    "/conversations/{conversation_id}/close"
)
def close_conversation(
    conversation_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    session = _require_participant(
        authorization
    )

    conversation = _get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    _verify_conversation_access(
        conversation,
        session,
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE conversations
            SET
                status = 'closed',
                updated_at = ?
            WHERE id = ?
            """,
            (
                _now(),
                conversation_id,
            ),
        )

        connection.commit()

        updated = connection.execute(
            """
            SELECT *
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

        return {
            "status": "success",
            "conversation": dict(
                updated
            ),
        }

    finally:
        connection.close()