"""Editable documents: import from source, branches, history, save, export."""

import json
import uuid

from sqlalchemy import text

from app.core.errors import Conflict, NotFound, Validation
from app.security.authorize import authorize
from app.security.permissions import allowed_actions
from app.services import audit as audit_service
from app.services import docx_io, reviews, revisions
from app.services import files as files_service


def _uid() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%fZ")


def import_as_document(
    conn, *, actor_id: str, case_id: str, file_id: str, title: str | None = None
) -> dict:
    authorize(conn, actor_id, case_id, "doc.edit")
    file_row = conn.execute(
        text("SELECT * FROM source_files WHERE id = :f AND case_id = :c"),
        {"f": file_id, "c": case_id},
    ).first()
    if file_row is None:
        raise NotFound()
    if file_row.mime != files_service.DOCX_MIME:
        raise Validation("Only Word documents can be imported as editable documents.")
    row, data = files_service.open_for_read(conn, actor_id, case_id, file_id, download=False)
    blocks, warnings = docx_io.import_docx(data)
    doc_id = _uid()
    clean_title = title or row["filename"].rsplit(".", 1)[0].replace("_", " ").strip()
    conn.execute(
        text(
            "INSERT INTO documents (id, case_id, folder_id, title, origin_source_file_id, "
            "created_by) VALUES (:i, :c, :f, :t, :s, :u)"
        ),
        {
            "i": doc_id, "c": case_id, "f": row["folder_id"], "t": clean_title or "Untitled",
            "s": file_id, "u": actor_id,
        },
    )
    branch_id = _uid()
    conn.execute(
        text(
            "INSERT INTO branches (id, document_id, name, created_by) VALUES (:i, :d, 'main', :u)"
        ),
        {"i": branch_id, "d": doc_id, "u": actor_id},
    )
    revision_id = revisions.create_revision(
        conn,
        document_id=doc_id,
        branch_id=branch_id,
        blocks=blocks,
        kind="import",
        author_id=actor_id,
        note=f"Imported from {row['filename']}",
        parents=[],
    )
    conn.execute(
        text("UPDATE branches SET head_revision_id = :r WHERE id = :b"),
        {"r": revision_id, "b": branch_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="document.import",
        object_type="document", object_id=doc_id, revision_id=revision_id,
    )
    return {
        "document_id": doc_id, "branch_id": branch_id, "revision_id": revision_id,
        "warnings": warnings,
    }


def _default_branch(conn, document_id: str, branch_id: str | None = None) -> dict:
    if branch_id:
        row = conn.execute(
            text("SELECT * FROM branches WHERE id = :b AND document_id = :d"),
            {"b": branch_id, "d": document_id},
        ).first()
    else:
        row = conn.execute(
            text(
                "SELECT * FROM branches WHERE document_id = :d "
                "ORDER BY CASE WHEN name = 'main' THEN 0 ELSE 1 END, created_at LIMIT 1"
            ),
            {"d": document_id},
        ).first()
    if row is None:
        raise NotFound()
    return dict(row._mapping)


def _branch_view(row: dict) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "head_revision_id": row["head_revision_id"],
        "created_from_revision_id": row["created_from_revision_id"],
    }


def _import_warnings(conn, document: dict) -> dict:
    source_id = document.get("origin_source_file_id")
    if not source_id:
        return {}
    row = conn.execute(
        text("SELECT import_warnings FROM source_files WHERE id = :s"), {"s": source_id}
    ).first()
    if row is None or not row[0]:
        return {}
    try:
        return json.loads(row[0])
    except json.JSONDecodeError:
        return {}


def list_documents(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT d.id, d.title, d.folder_id, d.origin_source_file_id, d.created_at, "
            "(SELECT b.id FROM branches b WHERE b.document_id = d.id AND b.name = 'main' "
            " LIMIT 1) AS main_branch_id, "
            "(SELECT b.head_revision_id FROM branches b WHERE b.document_id = d.id AND "
            " b.name = 'main' LIMIT 1) AS head_revision_id, "
            "(SELECT COUNT(*) FROM revisions r WHERE r.document_id = d.id) AS revisions "
            "FROM documents d WHERE d.case_id = :c ORDER BY d.created_at"
        ),
        {"c": case_id},
    ).fetchall()
    return [
        {
            "id": r[0], "title": r[1], "folder_id": r[2],
            "origin_source_file_id": r[3], "created_at": r[4],
            "main_branch_id": r[5], "head_revision_id": r[6], "revision_count": int(r[7]),
        }
        for r in rows
    ]


def get_document(conn, user_id: str, document_id: str, branch_id: str | None = None) -> dict:
    document = revisions.document_for_user(conn, user_id, document_id, "doc.read")
    branch = _default_branch(conn, document_id, branch_id)
    branches = conn.execute(
        text(
            "SELECT * FROM branches WHERE document_id = :d "
            "ORDER BY CASE WHEN name = 'main' THEN 0 ELSE 1 END, created_at"
        ),
        {"d": document_id},
    ).fetchall()
    head = branch["head_revision_id"]
    blocks: list[dict] = []
    content_hash = ""
    if head:
        head_row = revisions.revision_row(conn, head)
        if head_row is not None:
            blocks = revisions.load_blocks(conn, head)
            content_hash = head_row["content_hash"]
    role = authorize(conn, user_id, document["case_id"], "doc.read")
    return {
        "id": document["id"],
        "case_id": document["case_id"],
        "title": document["title"],
        "origin_source_file_id": document.get("origin_source_file_id"),
        "main_branch_id": _default_branch(conn, document_id)["id"],
        "branch": _branch_view(branch),
        "head_revision_id": head,
        "content_hash": content_hash,
        "blocks": blocks,
        "branches": [_branch_view(dict(row._mapping)) for row in branches],
        "import_warnings": _import_warnings(conn, document),
        "my_role": role,
        "allowed_actions": allowed_actions(role),
    }


def list_branches(conn, user_id: str, document_id: str) -> list[dict]:
    revisions.document_for_user(conn, user_id, document_id, "doc.read")
    rows = conn.execute(
        text(
            "SELECT * FROM branches WHERE document_id = :d "
            "ORDER BY CASE WHEN name = 'main' THEN 0 ELSE 1 END, created_at"
        ),
        {"d": document_id},
    ).fetchall()
    return [_branch_view(dict(row._mapping)) for row in rows]


def create_branch(conn, *, actor_id: str, document_id: str, name: str,
                  from_revision_id: str) -> dict:
    document = revisions.document_for_user(conn, actor_id, document_id, "branch.create")
    clean = name.strip()[:60]
    if not clean:
        raise Validation("Give the branch a name.")
    existing = conn.execute(
        text("SELECT id FROM branches WHERE document_id = :d AND name = :n"),
        {"d": document_id, "n": clean},
    ).first()
    if existing is not None:
        raise Validation("A branch with that name already exists.")
    source = revisions.revision_row(conn, from_revision_id)
    if source is None or source["document_id"] != document_id:
        raise NotFound()
    blocks = revisions.load_blocks(conn, from_revision_id)
    branch_id = _uid()
    conn.execute(
        text(
            "INSERT INTO branches (id, document_id, name, created_from_revision_id, created_by) "
            "VALUES (:i, :d, :n, :f, :u)"
        ),
        {"i": branch_id, "d": document_id, "n": clean, "f": from_revision_id, "u": actor_id},
    )
    revision_id = revisions.create_revision(
        conn,
        document_id=document_id,
        branch_id=branch_id,
        blocks=blocks,
        kind="manual",
        author_id=actor_id,
        note=f"Branched from r {from_revision_id[:8]}",
        parents=[from_revision_id],
    )
    conn.execute(
        text("UPDATE branches SET head_revision_id = :r WHERE id = :b"),
        {"r": revision_id, "b": branch_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=document["case_id"], action="branch.create",
        object_type="branch", object_id=branch_id, revision_id=revision_id,
    )
    return {"id": branch_id, "name": clean, "head_revision_id": revision_id,
            "created_from_revision_id": from_revision_id}


def list_revisions(conn, user_id: str, document_id: str,
                   branch_id: str | None = None) -> list[dict]:
    revisions.document_for_user(conn, user_id, document_id, "doc.read")
    params: dict = {"d": document_id}
    clause = ""
    if branch_id:
        branch = conn.execute(
            text("SELECT id FROM branches WHERE id = :b AND document_id = :d"),
            {"b": branch_id, "d": document_id},
        ).first()
        if branch is None:
            raise NotFound()
        clause = " AND r.branch_id = :b"
        params["b"] = branch_id
    rows = conn.execute(
        text(
            "SELECT r.id, r.document_id, r.branch_id, b.name AS branch_name, r.kind, "
            "r.author_id, u.name AS author_name, r.note, r.content_hash, r.created_at "
            "FROM revisions r JOIN branches b ON b.id = r.branch_id "
            "LEFT JOIN users u ON u.id = r.author_id "
            "WHERE r.document_id = :d" + clause + " ORDER BY r.created_at DESC, r.id DESC"
        ),
        params,
    ).fetchall()
    items = []
    for row in rows:
        items.append(
            {
                "id": row[0], "document_id": row[1], "branch_id": row[2],
                "branch_name": row[3], "kind": row[4], "author_id": row[5],
                "author_name": row[6], "note": row[7], "content_hash": row[8],
                "created_at": row[9], "parents": revisions.parents_of(conn, row[0]),
            }
        )
    return items


def get_revision(conn, user_id: str, revision_id: str) -> dict:
    row = revisions.revision_row(conn, revision_id)
    if row is None:
        raise NotFound()
    document = revisions.document_for_user(conn, user_id, row["document_id"], "doc.read")
    branch = conn.execute(
        text("SELECT name FROM branches WHERE id = :b"), {"b": row["branch_id"]}
    ).first()
    return {
        "id": row["id"], "document_id": row["document_id"], "branch_id": row["branch_id"],
        "branch_name": branch[0] if branch else "", "kind": row["kind"],
        "author_id": row["author_id"], "author_name": row.get("author_name"),
        "note": row["note"], "content_hash": row["content_hash"],
        "created_at": row["created_at"], "parents": revisions.parents_of(conn, revision_id),
        "blocks": revisions.load_blocks(conn, revision_id),
        "case_id": document["case_id"],
    }


def save_version(conn, *, actor_id: str, document_id: str, branch_id: str,
                 note: str | None = None) -> str:
    context = revisions.branch_for_user(conn, actor_id, document_id, branch_id, "doc.edit")
    document = context["document"]
    head = context["branch"]["head_revision_id"]
    if head is None:
        raise Conflict("This branch has no version to save yet.")
    blocks = revisions.load_blocks(conn, head)
    revision_id = revisions.create_revision(
        conn,
        document_id=document_id,
        branch_id=branch_id,
        blocks=blocks,
        kind="manual",
        author_id=actor_id,
        note=(note or "Saved version").strip()[:200],
        parents=[head],
    )
    revisions.cas_head(conn, branch_id, head, revision_id)
    from app.services import comments

    comments.reanchor_comments(
        conn, document_id=document_id, branch_id=branch_id, blocks=blocks
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=document["case_id"], action="revision.save",
        object_type="revision", object_id=revision_id, revision_id=revision_id,
    )
    reviews.on_branch_changed(conn, branch_id=branch_id, actor_id=actor_id)
    return revision_id


def export_document(
    conn, *, user_id: str, document_id: str, revision_id: str | None = None
) -> tuple[str, bytes, bool]:
    document = revisions.document_for_user(conn, user_id, document_id, "file.download")
    if revision_id is None:
        branch = _default_branch(conn, document_id)
        revision_id = branch["head_revision_id"]
    if not revision_id:
        raise NotFound()
    row = revisions.revision_row(conn, revision_id)
    if row is None or row["document_id"] != document_id:
        raise NotFound()
    blocks = revisions.load_blocks(conn, revision_id)
    merged = conn.execute(
        text("SELECT 1 FROM merge_records WHERE revision_id = :r"), {"r": revision_id}
    ).first()
    approved = merged is not None
    data = docx_io.export_docx(blocks, approved=approved)
    filename = f"{document['title']}.docx".replace(" ", "_")
    audit_service.record(
        conn, actor_id=user_id, case_id=document["case_id"], action="document.export",
        object_type="revision", object_id=revision_id, revision_id=revision_id,
        meta={"approved": approved, "content_hash": row["content_hash"]},
    )
    return filename, data, approved
