"""Case-scoped FTS5 search joined to live membership in the same statement."""

from sqlalchemy import text

from app.security.authorize import authorize


def search_case(conn, user_id: str, case_id: str, query: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    trimmed = query.strip()
    if not trimmed:
        return []
    rows = conn.execute(
        text(
            "SELECT s.source_file_id, s.title, snippet(search_index, 3, '[', ']', '…', 12) "
            "FROM search_index s "
            "JOIN source_files f ON f.id = s.source_file_id "
            "JOIN case_memberships m ON m.case_id = f.case_id "
            "WHERE search_index MATCH :q AND s.case_id = :c AND f.status = 'active' "
            "AND m.user_id = :u AND m.status = 'active' "
            "ORDER BY rank LIMIT 20"
        ),
        {"q": _fts_query(trimmed), "c": case_id, "u": user_id},
    ).fetchall()
    return [
        {"file_id": row[0], "title": row[1], "snippet": row[2]} for row in rows
    ]


def _fts_query(raw: str) -> str:
    cleaned = "".join(ch for ch in raw.replace('"', '""') if ch.isprintable())
    return f'"{cleaned}"'
