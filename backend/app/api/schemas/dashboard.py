"""Dashboard response schema."""

from pydantic import BaseModel


class DashboardCase(BaseModel):
    id: str
    code: str
    name: str


class DashboardResponse(BaseModel):
    role: str
    sentences: list[str]
    metrics: dict[str, int]
    alerts: list[dict]
    cases: list[DashboardCase]
