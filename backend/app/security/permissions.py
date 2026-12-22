"""THE permission matrix. Single source of truth for case- and firm-level actions."""

CASE_ACTIONS_ALL = {
    "case.view", "file.preview", "file.download", "file.upload", "file.manage",
    "doc.read", "doc.edit", "comment.create", "comment.resolve", "branch.create",
    "review.request", "review.request_changes", "review.approve", "merge.execute",
    "ai.request", "context.manage", "case.manage_members",
}

PERMISSIONS: dict[str, set[str]] = {
    "partner": set(CASE_ACTIONS_ALL),
    "editor": {
        "case.view", "file.preview", "file.download", "file.upload", "file.manage",
        "doc.read", "doc.edit", "comment.create", "comment.resolve", "branch.create",
        "review.request", "ai.request", "context.manage",
    },
    "reviewer": {
        "case.view", "file.preview", "comment.create", "comment.resolve",
        "review.request_changes",
    },
}

FIRM_PERMISSIONS: dict[str, set[str]] = {
    "partner": {
        "case.create", "client.create", "firm.invite", "firm.manage_members",
        "firm.view_directory",
    },
    "editor": set(),
    "guest": set(),
}

FIRM_ACTIONS_ALL = set().union(*FIRM_PERMISSIONS.values())


def allowed_actions(role: str) -> list[str]:
    return sorted(PERMISSIONS.get(role, set()))


def display_firm_role(firm_role: str) -> str:
    """A guest firm membership is presented to the person as a reviewer."""
    return "reviewer" if firm_role == "guest" else firm_role
