"""The authorize() matrix at service level: 404 for non-members, 403 for missing actions."""

import pytest

from app.core.errors import Forbidden, NotFound, Validation
from app.db import connection as db
from app.security.authorize import authorize, authorize_firm
from app.security.permissions import PERMISSIONS, allowed_actions, display_firm_role
from app.services import access


def test_partner_actions_are_the_full_matrix():
    assert set(allowed_actions("partner")) == PERMISSIONS["partner"]


def test_editors_cannot_approve_or_merge():
    assert "review.approve" not in PERMISSIONS["editor"]
    assert "merge.execute" not in PERMISSIONS["editor"]
    assert "review.request" in PERMISSIONS["editor"]


def test_reviewers_are_read_and_comment_only():
    assert PERMISSIONS["reviewer"] == {
        "case.view", "file.preview", "comment.create", "comment.resolve",
        "review.request_changes",
    }


def test_guest_firm_role_displays_as_reviewer():
    assert display_firm_role("guest") == "reviewer"


def test_authorize_reads_live_membership_rows():
    with db.read() as conn:
        assert authorize(conn, "user-maya", "case-sahyadri", "merge.execute") == "partner"
        assert authorize(conn, "user-arjun", "case-sahyadri", "doc.edit") == "editor"
        assert authorize(conn, "user-kabir", "case-sahyadri", "case.view") == "reviewer"


def test_non_member_raises_not_found_for_missing_and_foreign():
    with db.read() as conn:
        for user_id in ("user-nisha", "user-kabir", "user-leena"):
            with pytest.raises(NotFound):
                authorize(conn, user_id, "case-aravali", "case.view")
            with pytest.raises(NotFound):
                authorize(conn, user_id, "case-none", "case.view")


def test_member_without_action_raises_forbidden():
    with db.read() as conn:
        with pytest.raises(Forbidden):
            authorize(conn, "user-kabir", "case-sahyadri", "doc.edit")
        with pytest.raises(Forbidden):
            authorize(conn, "user-arjun", "case-sahyadri", "merge.execute")


def test_firm_authorization_allows_only_partners():
    with db.read() as conn:
        assert authorize_firm(conn, "user-maya", "firm-mehtarao", "case.create") == "partner"
        with pytest.raises(NotFound):
            authorize_firm(conn, "user-leena", "firm-mehtarao", "case.create")
        with pytest.raises(Forbidden):
            authorize_firm(conn, "user-arjun", "firm-mehtarao", "case.create")
        with pytest.raises(Forbidden):
            authorize_firm(conn, "user-kabir", "firm-mehtarao", "firm.view_directory")


def test_role_ceiling_is_enforced_on_assignment():
    with db.write_tx() as conn:
        with pytest.raises(Validation):
            access.assign_member(
                conn, actor_id="user-maya", case_id="case-sahyadri",
                user_id="user-arjun", role="partner",
            )
        with pytest.raises(Validation):
            access.assign_member(
                conn, actor_id="user-maya", case_id="case-sahyadri",
                user_id="user-kabir", role="editor",
            )
        access.assign_member(
            conn, actor_id="user-maya", case_id="case-sahyadri",
            user_id="user-arjun", role="reviewer",
        )
        assert authorize(conn, "user-arjun", "case-sahyadri", "case.view") == "reviewer"
        access.assign_member(
            conn, actor_id="user-maya", case_id="case-sahyadri",
            user_id="user-arjun", role="editor",
        )
