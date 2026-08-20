from pathlib import Path
from typing import Any
import re


def _clean_text(text: str) -> str:
    """Normalize extracted text without destroying useful line structure."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_pdf_text(path: Path) -> tuple[str, int]:
    """Extract text from a normal text-based PDF."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[str] = []

    for page in reader.pages:
        pages.append(page.extract_text() or "")

    return _clean_text("\n\n".join(pages)), len(reader.pages)


def _ocr_pdf(path: Path) -> str:
    """
    OCR fallback for scanned PDFs.

    Uses PyMuPDF to render PDF pages and Tesseract to read them.
    """
    import fitz
    import pytesseract
    from PIL import Image

    document = fitz.open(str(path))
    pages: list[str] = []

    try:
        for page in document:
            pix = page.get_pixmap(
                matrix=fitz.Matrix(2, 2),
                alpha=False,
            )

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples,
            )

            pages.append(pytesseract.image_to_string(image))

    finally:
        document.close()

    return _clean_text("\n\n".join(pages))


def _extract_docx_text(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))

    chunks: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            chunks.append(text)

    for table_index, table in enumerate(doc.tables, start=1):
        chunks.append(f"[TABLE {table_index}]")

        for row in table.rows:
            values = [
                cell.text.strip()
                for cell in row.cells
            ]

            values = [value for value in values if value]

            if values:
                chunks.append(" | ".join(values))

    return _clean_text("\n".join(chunks))


def _extract_excel_text(path: Path) -> str:
    """
    Supports both .xlsx and .xls.

    pandas handles the file type and gives us one normalized
    text representation for the extractor.
    """
    import pandas as pd

    excel = pd.ExcelFile(path)

    chunks: list[str] = []

    for sheet_name in excel.sheet_names:
        chunks.append(f"[SHEET: {sheet_name}]")

        frame = pd.read_excel(
            excel,
            sheet_name=sheet_name,
            header=None,
        )

        for row in frame.itertuples(index=False):
            values = []

            for value in row:
                if value is None:
                    continue

                value = str(value).strip()

                if value and value.lower() != "nan":
                    values.append(value)

            if values:
                chunks.append(" | ".join(values))

    return _clean_text("\n".join(chunks))


def _extract_image_text(path: Path) -> str:
    from PIL import Image
    import pytesseract

    image = Image.open(path)

    return _clean_text(
        pytesseract.image_to_string(image)
    )


def parse_document(path: Path, suffix: str) -> dict[str, Any]:
    """
    Convert supported documents into normalized text.

    OCR is used automatically when normal PDF extraction
    produces little or no text.
    """

    metadata: dict[str, Any] = {
        "source": "local",
        "file_type": suffix,
        "ocr": False,
    }

    text = ""

    if suffix == ".pdf":
        text, page_count = _extract_pdf_text(path)

        metadata["pages"] = page_count

        # Scanned/image-only PDF fallback.
        if len(text.strip()) < 50:
            text = _ocr_pdf(path)
            metadata["ocr"] = True

    elif suffix == ".docx":
        text = _extract_docx_text(path)

    elif suffix in {".xlsx", ".xls"}:
        text = _extract_excel_text(path)

    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        text = _extract_image_text(path)
        metadata["ocr"] = True

    else:
        raise ValueError(
            f"Unsupported document type: {suffix}"
        )

    metadata["characters"] = len(text)

    return {
        "text": text,
        "metadata": metadata,
    }