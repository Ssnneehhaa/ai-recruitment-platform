from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from app.schemas.entities import WorkExperience


# ============================================================
# RESULT TYPES
# ============================================================

@dataclass
class NormalizedExperience:
    experience: WorkExperience
    confidence: float
    source_text: str


# ============================================================
# DATE HELPERS
# ============================================================

MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


DATE_TOKEN = (
    r"(?:"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|"
    r"Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)"
    r"\s*[\-/,]?\s*\d{4}"
    r"|"
    r"\d{4}"
    r")"
)


DATE_RANGE_PATTERN = re.compile(
    rf"(?P<start>{DATE_TOKEN})"
    rf"\s*(?:-|–|—|to)\s*"
    rf"(?P<end>{DATE_TOKEN}|present|current)",
    re.IGNORECASE,
)


SINGLE_DATE_PATTERN = re.compile(
    rf"\b{DATE_TOKEN}\b",
    re.IGNORECASE,
)


def _parse_date_token(
    value: str,
    *,
    is_end: bool = False,
) -> date | None:
    """
    Convert strings such as:

    Jan 2022
    January 2022
    2022

    into dates.

    For a year-only start, use January.
    For a year-only end, use December.
    """

    value = value.strip().lower()

    if value in {"present", "current"}:
        today = date.today()
        return date(
            today.year,
            today.month,
            today.day,
        )

    match = re.search(
        r"(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|"
        r"apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
        r"aug(?:ust)?|sep(?:t(?:ember)?)?|"
        r"oct(?:ober)?|nov(?:ember)?|"
        r"dec(?:ember)?)\s*)?"
        r"(\d{4})",
        value,
        re.IGNORECASE,
    )

    if not match:
        return None

    month_name = match.group(1)
    year = int(match.group(2))

    if month_name:
        month = MONTHS[month_name.lower()]
    else:
        month = 12 if is_end else 1

    return date(
        year,
        month,
        1,
    )


def _extract_date_range(
    text: str,
) -> tuple[date | None, date | None]:
    match = DATE_RANGE_PATTERN.search(
        text
    )

    if not match:
        return None, None

    start = _parse_date_token(
        match.group("start")
    )

    end = _parse_date_token(
        match.group("end"),
        is_end=True,
    )

    return start, end


# ============================================================
# TEXT HELPERS
# ============================================================

def _clean(text: str) -> str:
    text = text.strip()

    text = re.sub(
        r"^[\s|:;,\-\u2022*]+",
        "",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def _split_lines(text: str) -> list[str]:
    return [
        _clean(line)
        for line in text.splitlines()
        if _clean(line)
    ]


def _extract_title(
    text: str,
) -> str:
    """
    Heuristic title detection for common resume lines.
    """

    lines = _split_lines(text)

    title_labels = (
        "role",
        "title",
        "position",
        "designation",
    )

    for line in lines:
        match = re.match(
            r"(?i)^\s*(?:"
            + "|".join(title_labels)
            + r")\s*[:\-]\s*(.+)$",
            line,
        )

        if match:
            return _clean(
                match.group(1)
            )

    # Fallback: first reasonably short line that isn't
    # obviously a date/contact/company line.
    for line in lines[:5]:

        lower = line.lower()

        if any(
            token in lower
            for token in (
                "@",
                "linkedin.com",
                "github.com",
            )
        ):
            continue

        if len(line) > 100:
            continue

        if SINGLE_DATE_PATTERN.search(
            line
        ):
            continue

        words = line.split()

        if 2 <= len(words) <= 8:
            return line

    return ""


def _extract_company(
    text: str,
) -> str:
    """
    Detect common company labels.

    Falls back to an empty value if company
    cannot be identified safely.
    """

    lines = _split_lines(text)

    for line in lines:

        match = re.match(
            r"(?i)^\s*(?:"
            r"company|organization|employer"
            r")\s*[:\-]\s*(.+)$",
            line,
        )

        if match:
            return _clean(
                match.group(1)
            )

    return ""


def _extract_responsibilities(
    text: str,
) -> list[str]:
    """
    Keep bullet-like lines as responsibilities.
    """

    lines = _split_lines(text)

    responsibilities: list[str] = []

    for line in lines:

        if line.startswith(
            (
                "•",
                "-",
                "*",
            )
        ):
            value = _clean(line)

            if value:
                responsibilities.append(
                    value
                )

    return responsibilities[:50]


# ============================================================
# NORMALIZE ONE EXPERIENCE RECORD
# ============================================================

def normalize_experience_record(
    record: dict[str, Any],
) -> NormalizedExperience:
    """
    Convert the current extractor output:

    {
        "details": "...",
        "dates": ["2021", "2025"]
    }

    into the canonical WorkExperience schema.

    This intentionally does not invent company/title when
    the source does not provide them clearly.
    """

    details = _clean(
        str(
            record.get("details", "")
        )
    )

    start_date = None
    end_date = None

    # --------------------------------------------------------
    # Prefer dates already extracted by the parser.
    # --------------------------------------------------------

    dates = record.get("dates")

    if isinstance(dates, list):
        if len(dates) >= 1:
            start_date = _parse_date_token(
                str(dates[0])
            )

        if len(dates) >= 2:
            end_date = _parse_date_token(
                str(dates[1]),
                is_end=True,
            )

    # --------------------------------------------------------
    # If dates weren't usable, inspect the details text.
    # --------------------------------------------------------

    if (
        start_date is None
        or end_date is None
    ):
        parsed_start, parsed_end = (
            _extract_date_range(details)
        )

        if start_date is None:
            start_date = parsed_start

        if end_date is None:
            end_date = parsed_end

    title = _extract_title(
        details
    )

    company = _extract_company(
        details
    )

    responsibilities = (
        _extract_responsibilities(
            details
        )
    )

    # --------------------------------------------------------
    # Confidence
    # --------------------------------------------------------

    confidence = 0.50

    if title:
        confidence += 0.10

    if company:
        confidence += 0.10

    if start_date:
        confidence += 0.15

    if end_date:
        confidence += 0.15

    confidence = min(
        confidence,
        1.0,
    )

    work_experience = WorkExperience(
        title=title,
        company=company,
        start_date=start_date,
        end_date=end_date,
        current=False,
        responsibilities=responsibilities,
    )

    return NormalizedExperience(
        experience=work_experience,
        confidence=confidence,
        source_text=details,
    )


# ============================================================
# NORMALIZE ALL EXPERIENCE
# ============================================================

def normalize_experience(
    records: list[dict[str, Any]],
) -> list[NormalizedExperience]:
    """
    Normalize all extracted experience records.
    """

    results: list[
        NormalizedExperience
    ] = []

    for record in records:

        if not isinstance(
            record,
            dict,
        ):
            continue

        normalized = (
            normalize_experience_record(
                record
            )
        )

        if not (
            normalized.experience.title
            or normalized.experience.company
            or normalized.experience.start_date
            or normalized.source_text
        ):
            continue

        results.append(
            normalized
        )

    return results