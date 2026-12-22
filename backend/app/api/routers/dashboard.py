"""Dashboard aggregates for the signed-in person."""

from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.schemas.dashboard import DashboardResponse
from app.db import connection as db
from app.services import dashboard as dashboard_service

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", operation_id="dashboard")
def dashboard(user: dict = Depends(current_user)) -> DashboardResponse:
    from app.services.firm import firm_for_user

    with db.read() as conn:
        firm = firm_for_user(conn, user["id"])
        role = "reviewer"
        if firm is not None:
            role = "reviewer" if firm["role"] == "guest" else firm["role"]
        return DashboardResponse(**dashboard_service.dashboard(conn, user["id"], role))
