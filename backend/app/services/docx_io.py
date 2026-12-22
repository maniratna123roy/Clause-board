"""DOCX import/export: headings, lists, bold/italic runs, NFC Hindi, warnings."""

import io
import unicodedata
import uuid
import zipfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches

DEVANAGARI_FONT = "Noto Sans Devanagari"


def _uid() -> str:
    return f"b_{uuid.uuid4().hex[:16]}"


def _is_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _runs(paragraph) -> list[dict]:
    spans: list[dict] = []
    for run in paragraph.runs:
        text = unicodedata.normalize("NFC", run.text or "")
        if not text:
            continue
        marks: list[str] = []
        if run.bold:
            marks.append("bold")
        if run.italic:
            marks.append("italic")
        span: dict = {"t": text}
        if marks:
            span["marks"] = marks
        spans.append(span)
    if not spans and paragraph.text:
        spans = [{"t": unicodedata.normalize("NFC", paragraph.text)}]
    return _trim_spans(spans)


def _trim_spans(spans: list[dict]) -> list[dict]:
    while spans and not spans[0]["t"].lstrip():
        spans.pop(0)
    while spans and not spans[-1]["t"].rstrip():
        spans.pop()
    if not spans:
        return []
    spans[0] = {**spans[0], "t": spans[0]["t"].lstrip()}
    spans[-1] = {**spans[-1], "t": spans[-1]["t"].rstrip()}
    return [span for span in spans if span["t"]]


def block_text(block: dict) -> str:
    return "".join(span.get("t", "") for span in block.get("content", []))


def _list_kind(paragraph, style_name: str) -> tuple[str, int]:
    depth = 0
    ppr = paragraph._p.pPr
    if ppr is not None and ppr.numPr is not None:
        num_pr = ppr.numPr
        if num_pr.ilvl is not None and num_pr.ilvl.val is not None:
            depth = int(num_pr.ilvl.val)
        if style_name.startswith("List Bullet"):
            return "bullet", depth
        return "ordered", depth
    if style_name.startswith("List Bullet"):
        return "bullet", depth
    return "ordered", depth


def import_docx(data: bytes) -> tuple[list[dict], dict]:
    """Returns (rich blocks, import_warnings)."""
    document = Document(io.BytesIO(data))
    warnings = {
        "tables": len(document.tables),
        "images": len(document.inline_shapes),
        "headers": 0,
        "footers": 0,
        "tracked_changes": 0,
    }
    for section in document.sections:
        if section.header is not None and any(p.text for p in section.header.paragraphs):
            warnings["headers"] += 1
        if section.footer is not None and any(p.text for p in section.footer.paragraphs):
            warnings["footers"] += 1
    xml = document.element.xml
    warnings["tracked_changes"] = xml.count("<w:ins ") + xml.count("<w:del ")

    blocks: list[dict] = []
    for paragraph in document.paragraphs:
        spans = _runs(paragraph)
        if not spans:
            continue
        style = paragraph.style.name if paragraph.style is not None else ""
        block: dict = {"id": _uid(), "content": spans}
        if style.startswith("Heading"):
            digits = "".join(ch for ch in style if ch.isdigit())
            level = min(4, max(1, int(digits))) if digits else 2
            block.update({"type": "heading", "level": level})
        elif style == "Title":
            block.update({"type": "heading", "level": 1})
        elif style.startswith("List") or (
            paragraph._p.pPr is not None and paragraph._p.pPr.numPr is not None
        ):
            list_kind, depth = _list_kind(paragraph, style)
            block.update({"type": "list_item", "list": list_kind, "depth": depth})
        else:
            block.update({"type": "paragraph"})
        blocks.append(block)
    return blocks, {key: value for key, value in warnings.items() if value}


def parse_docx_blocks(data: bytes) -> tuple[list[dict], dict]:
    """Plain view used for source file parsing: type + text per paragraph."""
    rich, warnings = import_docx(data)
    plain = []
    for block in rich:
        plain.append(
            {
                "type": block["type"],
                "text": block_text(block),
                **({"level": block["level"]} if "level" in block else {}),
                **({"list": block["list"]} if "list" in block else {}),
            }
        )
    return plain, warnings


def _set_complex_script(run) -> None:
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:cs"), DEVANAGARI_FONT)
    rfonts.set(qn("w:hAnsi"), DEVANAGARI_FONT)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:bidi"), "hi-IN")
    rpr.append(lang)


def _write_spans(paragraph, spans: list[dict]) -> None:
    for span in spans:
        run = paragraph.add_run(unicodedata.normalize("NFC", span.get("t", "")))
        marks = span.get("marks") or []
        if "bold" in marks:
            run.bold = True
        if "italic" in marks:
            run.italic = True
        if _is_devanagari(span.get("t", "")):
            _set_complex_script(run)


def export_docx(blocks: list[dict], approved: bool = False) -> bytes:
    document = Document()
    label = "Approved" if approved else "UNAPPROVED DRAFT"
    for section in document.sections:
        header = section.header.paragraphs[0]
        header.add_run(label)
    for block in blocks:
        block_type = block.get("type", "paragraph")
        style: str | None = None
        if block_type == "heading":
            style = f"Heading {max(1, min(4, int(block.get('level', 2))))}"
        elif block_type == "list_item":
            style = "List Bullet" if block.get("list") == "bullet" else "List Number"
        paragraph = document.add_paragraph(style=style) if style else document.add_paragraph()
        depth = int(block.get("depth") or 0)
        if depth:
            paragraph.paragraph_format.left_indent = Inches(0.25 * depth)
        _write_spans(paragraph, block.get("content", []))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def docx_has_valid_zip(data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile:
        return False
    return "[Content_Types].xml" in names and "word/document.xml" in names
