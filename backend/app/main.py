from pathlib import Path
import uuid
import os

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from .services.parser import parse_document
from app.services.autofill import extract_candidate_info

# Matching API
from app.api.auth import router as auth_router
from app.api.matching import router as matching_router
from app.api.candidate import router as candidate_router
from app.api.jobs import router as jobs_router
from app.api.applications import router as applications_router
from app.api.recruiter import router as recruiter_router
from app.api.notifications import router as notifications_router
from app.api.discovery import router as discovery_router
from app.api.employer_applications import (
    router as employer_applications_router,
)
from app.api.reels import router as reels_router
from app.api.messages import router as messages_router

# Local database
from app.db.local_db import init_db


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="AI Recruitment Platform",
    version="0.1.0",
)


# ============================================================
# CORS
# ============================================================

frontend_origin = os.getenv(
    "FRONTEND_ORIGIN"
)

allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

if frontend_origin:
    allowed_origins.append(
        frontend_origin.rstrip("/")
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# DIRECTORIES
# ============================================================

UPLOAD_DIR = Path(
    "./uploads"
)

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# SUPPORTED DOCUMENT TYPES
# ============================================================

ALLOWED = {
    ".pdf": "PDF",
    ".docx": "DOCX",
    ".xlsx": "XLSX",
    ".xls": "XLS",
    ".png": "IMAGE",
    ".jpg": "IMAGE",
    ".jpeg": "IMAGE",
    ".webp": "IMAGE",
}


# ============================================================
# ROUTERS
# ============================================================

app.include_router(
    auth_router
)

app.include_router(
    messages_router
)

app.include_router(
    matching_router
)

app.include_router(
    admin_router
)

app.include_router(
    recruiter_router
)

app.include_router(
    candidate_router
)

app.include_router(
    jobs_router
)

app.include_router(
    applications_router
)

app.include_router(
    notifications_router
)

app.include_router(
    discovery_router
)

app.include_router(
    employer_applications_router
)

app.include_router(
    reels_router
)


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup_event():

    # Create/update local SQLite schema.
    init_db()

    # Populate/repair deterministic demo data.
    #
    # This is intentionally local-demo behavior.
    # Production authentication/database will replace this
    # once company infrastructure is available.
    try:
        from seed_demo import main as seed_demo_main

        seed_demo_main()

    except Exception as exc:
        # Do not prevent the API from starting if demo seeding
        # encounters an optional/demo-data issue.
        print(
            f"[startup] Demo seed warning: {exc}"
        )


# ============================================================
# HEALTH
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "ok",
        "service": "ai-recruitment-api",
    }


# ============================================================
# DATABASE HEALTH
# ============================================================

@app.get("/health/db")
def database_health():
    """
    Check local SQLite database availability.
    """

    try:

        init_db()

        return {
            "status": "ok",
            "database": "local sqlite",
        }

    except Exception as exc:

        return {
            "status": "error",
            "database": "disconnected",
            "detail": str(exc),
        }


# ============================================================
# SIMPLE BACKEND DEMO
# ============================================================

@app.get(
    "/demo",
    response_class=HTMLResponse,
)
def demo():

    return """
    <!doctype html>
    <html>
    <head>
        <title>AI Recruitment Autofill Demo</title>

        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 900px;
                margin: 40px auto;
                padding: 0 20px;
            }

            button {
                padding: 10px 18px;
                cursor: pointer;
            }

            pre {
                background: #f4f4f4;
                padding: 16px;
                border-radius: 8px;
                white-space: pre-wrap;
            }
        </style>
    </head>

    <body>

        <h1>
            AI Recruitment — Document Autofill Demo
        </h1>

        <p>
            Upload a PDF, DOCX, XLS/XLSX, or image.
            The backend extracts candidate information
            and returns an application autofill payload.
        </p>

        <input
            id="file"
            type="file"
            accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg,.webp"
        />

        <button onclick="upload()">
            Extract & Autofill
        </button>

        <pre id="out">
Waiting for a document…
        </pre>

        <script>

        async function upload() {

            const fileInput =
                document.getElementById("file");

            const output =
                document.getElementById("out");

            const file =
                fileInput.files[0];

            if (!file) {
                alert("Choose a file first");
                return;
            }

            const formData =
                new FormData();

            formData.append(
                "file",
                file
            );

            output.textContent =
                "Processing…";

            try {

                const response =
                    await fetch(
                        "/documents/autofill",
                        {
                            method: "POST",
                            body: formData
                        }
                    );

                const result =
                    await response.json();

                output.textContent =
                    JSON.stringify(
                        result,
                        null,
                        2
                    );

            } catch (error) {

                output.textContent =
                    "Request failed: "
                    + error.message;
            }
        }

        </script>
    </body>
    </html>
    """


# ============================================================
# DOCUMENT AUTOFILL
# ============================================================

@app.post(
    "/documents/autofill"
)
async def document_autofill(
    file: UploadFile = File(...)
):

    suffix = Path(
        file.filename or ""
    ).suffix.lower()

    if suffix not in ALLOWED:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Unsupported file type: {suffix}"
            ),
        )

    content = await file.read()

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=(
                "Maximum upload size is 10 MB"
            ),
        )

    document_id = str(
        uuid.uuid4()
    )

    saved = (
        UPLOAD_DIR
        / f"{document_id}{suffix}"
    )

    saved.write_bytes(
        content
    )

    parsed = parse_document(
        saved,
        suffix,
    )

    autofill = extract_candidate_info(
        parsed["text"]
    )

    return {
        "document_id": document_id,
        "filename": file.filename,
        "document_type": ALLOWED[suffix],
        "autofill": autofill,
        "parser_metadata": parsed.get(
            "metadata",
            {},
        ),
    }
