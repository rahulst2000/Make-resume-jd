from pathlib import Path

import pdfplumber
from docx import Document


def extract_pdf_text(filepath: Path) -> str:
    with pdfplumber.open(filepath) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return " ".join(pages).strip()


def extract_docx_text(filepath: Path) -> str:
    document = Document(filepath)
    return " ".join(paragraph.text for paragraph in document.paragraphs).strip()


def extract_text(filepath: str | Path) -> str:
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_pdf_text(path)
    if suffix == ".docx":
        return extract_docx_text(path)
    return ""
