"""Files: validation, envelope encryption, parsing, indexing, folders, replacement."""

import uuid

from sqlalchemy import text

from app.core.config import get_settings
from app.core.errors import NotFound, Validation
from app.security import crypto
from app.security.authorize import authorize as require_case
from app.services import audit as audit_service
from app.services import docx_io, pdf_text

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MIME = "application/pdf"


def _uid() -> str:
    return uuid.uuid4().hex


def validate_upload(filename: str, data: bytes) -> str:
    lowered = filename.lower()
    if lowered.endswith(".docx"):
        if not docx_io.docx_has_valid_zip(data):
            raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")
        cap = get_settings().max_upload_mb * 1024 * 1024
        if not pdf_text.zip_within_limits(data, max_uncompressed=cap * 5, max_entries=500):
            raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")
        return DOCX_MIME
    if lowered.endswith(".pdf"):
        if not pdf_text.pdf_has_valid_magic(data):
            raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")
        return PDF_MIME
    raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")


def _sanitize(filename: str) -> str:
    name = filename.replace("\\", "/").split("/")[-1].strip() or "file"
    return name[:120]


def _parse_blocks(data: bytes, mime: str) -> tuple[list[dict], dict]:
    if mime == DOCX_MIME:
        blocks, warnings = docx_io.parse_docx_blocks(data)
        for block in blocks:
            block.setdefault("page", 1)
        return blocks, warnings
    blocks, pages = pdf_text.extract_pdf_paragraphs(data)
    return blocks, {"pages": pages, "tables": 0, "images": 0, "headers": 0}


def _index_blocks(conn, case_id: str, file_id: str, filename: str, blocks: list[dict]) -> None:
    body = "\n".join(block["text"] for block in blocks)
    conn.execute(
        text("INSERT INTO search_index (case_id, source_file_id, title, body) "
             "VALUES (:c, :f, :t, :b)"),
        {"c": case_id, "f": file_id, "t": _sanitize(filename), "b": body},
    )


def store_file(
    conn,
    *,
    actor_id: str,
    case_id: str,
    folder_id: str | None,
    filename: str,
    data: bytes,
    logical_source_id: str,
    source_revision: int = 1,
    replaces_id: str | None = None,
    expected_sha256: str | None = None,
    file_id: str | None = None,
) -> str:
    require_case(conn, actor_id, case_id, "file.upload")
    mime = validate_upload(filename, data)
    import hashlib

    sha = hashlib.sha256(data).hexdigest()
    if expected_sha256 and sha != expected_sha256:
        raise Validation("The uploaded file does not match its recorded checksum.")
    file_row_id = file_id or _uid()
    sealed = crypto.encrypt_file(file_row_id, case_id, data)
    crypto.write_blob(sealed["blob_name"], sealed["blob"])
    blocks, warnings = _parse_blocks(data, mime)
    conn.execute(
        text(
            "INSERT INTO source_files (id, case_id, folder_id, logical_source_id, source_revision, "
            "replaces_id, filename, mime, size, sha256, blob_path, wrapped_dek, nonce, key_id, "
            "status, import_warnings) VALUES (:i, :c, :f, :l, :r, :rep, :n, :m, :s, :sha, "
            ":b, :dek, :nonce, :k, 'active', :w)"
        ),
        {
            "i": file_row_id, "c": case_id, "f": folder_id, "l": logical_source_id,
            "r": source_revision, "rep": replaces_id, "n": _sanitize(filename), "m": mime,
            "s": sealed["size"], "sha": sealed["sha256"], "b": sealed["blob_name"],
            "dek": sealed["wrapped_dek"], "nonce": sealed["nonce"], "k": sealed["key_id"],
            "w": _warnings_json(warnings),
        },
    )
    for index, block in enumerate(blocks):
        conn.execute(
            text(
                "INSERT INTO source_blocks (id, source_file_id, idx, block_id, page, type, text) "
                "VALUES (:i, :f, :idx, :b, :p, :t, :x)"
            ),
            {
                "i": _uid(), "f": file_row_id, "idx": index, "b": _uid(),
                "p": block.get("page", 1), "t": block["type"], "x": block["text"],
            },
        )
    _index_blocks(conn, case_id, file_row_id, filename, blocks)
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="file.upload",
        object_type="source_file", object_id=file_row_id,
    )
    return file_row_id


def _warnings_json(warnings: dict) -> str:
    import json

    return json.dumps({key: value for key, value in warnings.items() if value})


def file_row(conn, user_id: str, case_id: str, file_id: str, action: str) -> dict:
    require_case(conn, user_id, case_id, action)
    row = conn.execute(
        text("SELECT * FROM source_files WHERE id = :f AND case_id = :c"),
        {"f": file_id, "c": case_id},
    ).first()
    if row is None:
        raise NotFound()
    return dict(row._mapping)


def open_for_read(
    conn, user_id: str, case_id: str, file_id: str, download: bool
) -> tuple[dict, bytes]:
    row = file_row(
        conn, user_id, case_id, file_id, "file.download" if download else "file.preview"
    )
    try:
        return row, crypto.decrypt_file(row)
    except Exception:
        raise Validation("This file can't be opened right now.") from None


def replace_source(
    conn, *, actor_id: str, case_id: str, logical_source_id: str, filename: str, data: bytes
) -> str:
    require_case(conn, actor_id, case_id, "file.upload")
    previous = conn.execute(
        text(
            "SELECT id, source_revision FROM source_files WHERE case_id = :c "
            "AND logical_source_id = :l ORDER BY source_revision DESC LIMIT 1"
        ),
        {"c": case_id, "l": logical_source_id},
    ).first()
    if previous is None:
        raise NotFound()
    new_id = store_file(
        conn, actor_id=actor_id, case_id=case_id, folder_id=None, filename=filename,
        data=data, logical_source_id=logical_source_id,
        source_revision=int(previous[1]) + 1, replaces_id=previous[0],
    )
    conn.execute(
        text("UPDATE source_files SET status = 'superseded' WHERE id = :i"),
        {"i": previous[0]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="file.replace",
        object_type="source_file", object_id=new_id,
    )
    from app.services import extraction

    extraction.extract_findings(
        conn, actor_id=actor_id, case_id=case_id, source_file_id=new_id
    )
    return new_id


def create_folder(conn, *, actor_id: str, case_id: str, name: str, parent_id: str | None) -> str:
    require_case(conn, actor_id, case_id, "file.manage")
    _ensure_unique_folder(conn, case_id, parent_id, name)
    folder_id = _uid()
    conn.execute(
        text("INSERT INTO folders (id, case_id, parent_id, name) VALUES (:i, :c, :p, :n)"),
        {"i": folder_id, "c": case_id, "p": parent_id, "n": name.strip()[:120]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="folder.create",
        object_type="folder", object_id=folder_id,
    )
    return folder_id


def _ensure_unique_folder(conn, case_id: str, parent_id: str | None, name: str) -> None:
    duplicate = conn.execute(
        text(
            "SELECT id FROM folders WHERE case_id = :c AND parent_id IS :p AND name = :n"
        ),
        {"c": case_id, "p": parent_id, "n": name.strip()[:120]},
    ).first()
    if duplicate is not None:
        raise Validation("A folder with that name already exists here.")


def _folder_descendants(conn, case_id: str, folder_id: str) -> set[str]:
    rows = conn.execute(
        text("SELECT id, parent_id FROM folders WHERE case_id = :c"), {"c": case_id}
    ).fetchall()
    children: dict[str | None, list[str]] = {}
    for row in rows:
        children.setdefault(row[1], []).append(row[0])
    seen: set[str] = set()
    stack = [folder_id]
    while stack:
        current = stack.pop()
        for child in children.get(current, []):
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return seen


def move_folder(conn, *, actor_id: str, case_id: str, folder_id: str,
                name: str | None, parent_id: str | None) -> None:
    require_case(conn, actor_id, case_id, "file.manage")
    folder = conn.execute(
        text("SELECT id FROM folders WHERE id = :f AND case_id = :c"),
        {"f": folder_id, "c": case_id},
    ).first()
    if folder is None:
        raise NotFound()
    if parent_id is not None:
        target = conn.execute(
            text("SELECT id FROM folders WHERE id = :p AND case_id = :c"),
            {"p": parent_id, "c": case_id},
        ).first()
        if target is None or parent_id == folder_id:
            raise Validation("Choose a folder in this case.")
        if folder_id in _folder_descendants(conn, case_id, parent_id):
            raise Validation("A folder can't be moved into its own subfolder.")
    if name is not None:
        _ensure_unique_folder(conn, case_id, parent_id, name)
    conn.execute(
        text("UPDATE folders SET name = COALESCE(:n, name), parent_id = :p WHERE id = :i"),
        {"n": name.strip()[:120] if name else None, "p": parent_id, "i": folder_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="folder.move",
        object_type="folder", object_id=folder_id,
    )


def rename_file(conn, *, actor_id: str, case_id: str, file_id: str,
                filename: str | None, folder_id: str | None) -> None:
    require_case(conn, actor_id, case_id, "file.manage")
    row = conn.execute(
        text("SELECT id FROM source_files WHERE id = :f AND case_id = :c"),
        {"f": file_id, "c": case_id},
    ).first()
    if row is None:
        raise NotFound()
    if folder_id is not None:
        folder = conn.execute(
            text("SELECT id FROM folders WHERE id = :p AND case_id = :c"),
            {"p": folder_id, "c": case_id},
        ).first()
        if folder is None:
            raise NotFound()
    conn.execute(
        text("UPDATE source_files SET filename = COALESCE(:n, filename), "
             "folder_id = COALESCE(:f, folder_id) WHERE id = :i"),
        {
            "n": _sanitize(filename) if filename else None,
            "f": folder_id,
            "i": file_id,
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="file.move",
        object_type="source_file", object_id=file_id,
    )


def tree(conn, user_id: str, case_id: str) -> dict:
    require_case(conn, user_id, case_id, "case.view")
    folders = conn.execute(
        text("SELECT id, parent_id, name FROM folders WHERE case_id = :c ORDER BY name"),
        {"c": case_id},
    ).fetchall()
    files = conn.execute(
        text(
            "SELECT id, folder_id, filename, logical_source_id, source_revision, status, mime, "
            "size, created_at FROM source_files WHERE case_id = :c ORDER BY filename"
        ),
        {"c": case_id},
    ).fetchall()
    return {
        "folders": [
            {"id": row[0], "parent_id": row[1], "name": row[2]} for row in folders
        ],
        "files": [
            {
                "id": row[0], "folder_id": row[1], "filename": row[2],
                "logical_source_id": row[3], "source_revision": row[4], "status": row[5],
                "mime": row[6], "size": row[7], "created_at": row[8],
            }
            for row in files
        ],
    }


def source_blocks(conn, user_id: str, case_id: str, file_id: str) -> list[dict]:
    row = file_row(conn, user_id, case_id, file_id, "case.view")
    blocks = conn.execute(
        text(
            "SELECT idx, page, type, text, block_id FROM source_blocks "
            "WHERE source_file_id = :f ORDER BY idx"
        ),
        {"f": row["id"]},
    ).fetchall()
    return [
        {"idx": r[0], "page": r[1], "type": r[2], "text": r[3], "block_id": r[4]}
        for r in blocks
    ]
