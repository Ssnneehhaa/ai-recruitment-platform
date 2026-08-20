import re
from typing import Any

from app.schemas.entities import (
    EmploymentType,
    JobDescription,
    JobRequirement,
    RequirementPriority,
    RequirementType,
    SalaryRange,
    WorkMode,
)


# ============================================================
# COMMON PATTERNS
# ============================================================

SALARY_PATTERN = re.compile(
    r"""
    (?:
        ₹?\s*(\d+(?:\.\d+)?)\s*
        (?:-|to)\s*
        ₹?\s*(\d+(?:\.\d+)?)\s*
        (?:LPA|Lakh(?:s)?|lakhs)?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

EXPERIENCE_PATTERN = re.compile(
    r"""
    (?:
        (\d+(?:\.\d+)?)\s*\+?\s*
        (?:years?|yrs?)
        (?:\s+of\s+experience)?
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


SECTION_NAMES = {
    "responsibilities": {
        "responsibilities",
        "roles and responsibilities",
        "role and responsibilities",
        "what you will do",
        "what you'll do",
        "job responsibilities",
    },
    "requirements": {
        "requirements",
        "required qualifications",
        "must have",
        "must-have",
        "mandatory skills",
        "required skills",
        "qualifications",
    },
    "preferred": {
        "preferred",
        "nice to have",
        "nice-to-have",
        "preferred qualifications",
        "good to have",
    },
    "skills": {
        "skills",
        "technical skills",
        "required skills",
        "core skills",
        "technologies",
        "tech stack",
    },
}


# ============================================================
# HELPERS
# ============================================================

def _lines(text: str) -> list[str]:
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]


def _clean(value: str) -> str:
    value = value.strip()

    value = re.sub(
        r"^[\s|:;,\-\u2022*]+",
        "",
        value,
    )

    return value.strip()


def _find_section(
    lines: list[str],
    names: set[str],
) -> list[str]:
    result: list[str] = []
    active = False

    all_sections: set[str] = set()

    for values in SECTION_NAMES.values():
        all_sections.update(
            item.lower().strip()
            for item in values
        )

    for line in lines:
        normalized = (
            line.lower()
            .strip(" :|-")
        )

        if normalized in names:
            active = True
            continue

        if active and normalized in all_sections:
            break

        if active:
            result.append(line)

    return result


def _first_matching_line(
    lines: list[str],
    keywords: list[str],
) -> str:
    for line in lines:
        lower = line.lower()

        if any(keyword in lower for keyword in keywords):
            return line

    return ""


# ============================================================
# TITLE
# ============================================================

def _extract_title(
    lines: list[str],
) -> str:
    title_keywords = [
        "job title",
        "position",
        "role",
        "designation",
    ]

    for line in lines[:30]:
        match = re.match(
            r"^\s*(?:Job Title|Position|Role|Designation)"
            r"\s*[:\-]\s*(.+)$",
            line,
            flags=re.IGNORECASE,
        )

        if match:
            return _clean(match.group(1))

    # Fallback:
    # choose the first short, title-like line.
    for line in lines[:15]:
        candidate = _clean(line)

        if not candidate:
            continue

        if len(candidate) > 80:
            continue

        lower = candidate.lower()

        if any(
            value in lower
            for value in [
                "job description",
                "about the company",
                "responsibilities",
                "requirements",
            ]
        ):
            continue

        return candidate

    return ""


# ============================================================
# LOCATION
# ============================================================

def _extract_location(
    text: str,
) -> str:
    patterns = [
        r"(?im)^\s*location\s*[:\-]\s*(.+)$",
        r"(?im)^\s*job location\s*[:\-]\s*(.+)$",
        r"(?im)^\s*based in\s*[:\-]\s*(.+)$",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
        )

        if match:
            return _clean(match.group(1))

    return ""


# ============================================================
# WORK MODE
# ============================================================

def _extract_work_mode(
    text: str,
) -> WorkMode | None:

    lower = text.lower()

    if "work from home" in lower:
        return WorkMode.REMOTE

    if "fully remote" in lower:
        return WorkMode.REMOTE

    if "remote" in lower:
        return WorkMode.REMOTE

    if "hybrid" in lower:
        return WorkMode.HYBRID

    if "work from office" in lower:
        return WorkMode.ONSITE

    if "on-site" in lower or "onsite" in lower:
        return WorkMode.ONSITE

    return None


# ============================================================
# EMPLOYMENT TYPE
# ============================================================

def _extract_employment_type(
    text: str,
) -> EmploymentType | None:

    lower = text.lower()

    if "internship" in lower or "intern" in lower:
        return EmploymentType.INTERNSHIP

    if "part-time" in lower:
        return EmploymentType.PART_TIME

    if "contract" in lower:
        return EmploymentType.CONTRACT

    if "temporary" in lower:
        return EmploymentType.TEMPORARY

    if "full-time" in lower or "full time" in lower:
        return EmploymentType.FULL_TIME

    return None


# ============================================================
# SALARY
# ============================================================

def _extract_salary(
    text: str,
) -> SalaryRange | None:

    salary_lines = [
        line
        for line in _lines(text)
        if "salary" in line.lower()
        or "lpa" in line.lower()
        or "compensation" in line.lower()
        or "ctc" in line.lower()
    ]

    for line in salary_lines:
        match = SALARY_PATTERN.search(line)

        if match:
            return SalaryRange(
                min_value=float(
                    match.group(1)
                ),
                max_value=float(
                    match.group(2)
                ),
            )

    return None


# ============================================================
# EXPERIENCE
# ============================================================

def _extract_min_experience(
    text: str,
) -> float | None:

    lines = _lines(text)

    for line in lines:
        lower = line.lower()

        if (
            "experience" not in lower
            and "years" not in lower
        ):
            continue

        match = EXPERIENCE_PATTERN.search(
            line
        )

        if match:
            return float(
                match.group(1)
            )

    return None


# ============================================================
# REQUIREMENT TYPE DETECTION
# ============================================================

def _guess_requirement_type(
    text: str,
) -> RequirementType:

    lower = text.lower()

    if any(
        keyword in lower
        for keyword in [
            "years experience",
            "years of experience",
            "experience",
        ]
    ):
        return RequirementType.EXPERIENCE

    if any(
        keyword in lower
        for keyword in [
            "bachelor",
            "master",
            "b.tech",
            "m.tech",
            "degree",
            "education",
        ]
    ):
        return RequirementType.EDUCATION

    if any(
        keyword in lower
        for keyword in [
            "certification",
            "certified",
            "license",
        ]
    ):
        return RequirementType.CERTIFICATION

    if any(
        keyword in lower
        for keyword in [
            "location",
            "based in",
            "relocate",
        ]
    ):
        return RequirementType.LOCATION

    return RequirementType.SKILL


# ============================================================
# REQUIREMENT EXTRACTION
# ============================================================

def _extract_requirements(
    text: str,
    section_name: str,
    priority: RequirementPriority,
) -> list[JobRequirement]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES[section_name],
    )

    results: list[JobRequirement] = []

    for line in section:
        value = _clean(line)

        if not value:
            continue

        # Remove common bullet formatting.
        value = re.sub(
            r"^[\-\u2022*]+\s*",
            "",
            value,
        )

        requirement_type = (
            _guess_requirement_type(value)
        )

        minimum_years = None

        if requirement_type == RequirementType.EXPERIENCE:
            match = EXPERIENCE_PATTERN.search(
                value
            )

            if match:
                minimum_years = float(
                    match.group(1)
                )

        results.append(
            JobRequirement(
                type=requirement_type,
                name=value,
                priority=priority,
                value=value,
                minimum_years=minimum_years,
            )
        )

    return results[:100]


# ============================================================
# RESPONSIBILITIES
# ============================================================

def _extract_responsibilities(
    text: str,
) -> list[str]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["responsibilities"],
    )

    return [
        _clean(line)
        for line in section
        if _clean(line)
    ][:100]


# ============================================================
# MAIN EXTRACTOR
# ============================================================

def extract_job_description(
    document_text: str,
) -> JobDescription:

    text = document_text.strip()

    title = _extract_title(
        _lines(text)
    )

    location = _extract_location(
        text
    )

    work_mode = _extract_work_mode(
        text
    )

    employment_type = (
        _extract_employment_type(text)
    )

    salary = _extract_salary(
        text
    )

    minimum_experience = (
        _extract_min_experience(text)
    )

    responsibilities = (
        _extract_responsibilities(text)
    )

    must_have = _extract_requirements(
        text,
        "requirements",
        RequirementPriority.MUST_HAVE,
    )

    preferred = _extract_requirements(
        text,
        "preferred",
        RequirementPriority.PREFERRED,
    )

    # If no explicit requirements section exists,
    # use the skills section as must-have requirements.
    if not must_have:
        must_have = _extract_requirements(
            text,
            "skills",
            RequirementPriority.MUST_HAVE,
        )

    if minimum_experience is not None:
        has_experience_requirement = any(
        requirement.type == RequirementType.EXPERIENCE
        and requirement.minimum_years is not None
        and requirement.minimum_years >= minimum_experience
        for requirement in must_have
    )

    if not has_experience_requirement:
        must_have.append(
            JobRequirement(
                type=RequirementType.EXPERIENCE,
                name=(
                    f"{minimum_experience} years "
                    "minimum experience"
                ),
                priority=(
                    RequirementPriority.MUST_HAVE
                ),
                value=minimum_experience,
                minimum_years=(
                    minimum_experience
                ),
            )
        )

    return JobDescription(
        title=title or "Untitled Job",
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        salary=salary,
        responsibilities=responsibilities,
        requirements=must_have,
        preferred_requirements=[
            item.name
            for item in preferred
        ],
        description=text,
    )