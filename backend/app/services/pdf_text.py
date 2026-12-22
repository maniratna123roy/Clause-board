"""PDF text extraction (pdfplumber) plus a magic-byte and zip-bomb guard shared with uploads."""

import io
import zipfile

from pdfplumber import PDF


def extract_pdf_paragraphs(data: bytes) -> tuple[list[dict], int]:
    """Returns (blocks with page numbers, page_count)."""
    blocks: list[dict] = []
    pages = 0
    with PDF(io.BytesIO(data)) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            pages += 1
            text = page.extract_text() or ""
            for line in text.splitlines():
                stripped = line.strip()
                if stripped:
                    blocks.append({"type": "paragraph", "text": stripped, "page": number})
    return blocks, pages


def pdf_has_valid_magic(data: bytes) -> bool:
    return data[:5] == b"%PDF-"


def zip_within_limits(data: bytes, max_uncompressed: int, max_entries: int) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if len(archive.infolist()) > max_entries:
                return False
            total = sum(info.file_size for info in archive.infolist())
            return total <= max_uncompressed
    except zipfile.BadZipFile:
        return False
