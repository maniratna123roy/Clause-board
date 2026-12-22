"""FastAPI dependencies adapting security to HTTP."""

from fastapi import Request

from app.core.errors import Unauthorized
from app.db import connection as db
from app.security.sessions import COOKIE_NAME, user_for_token


def current_user(request: Request) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    with db.read() as conn:
        user = user_for_token(conn, token)
    if user is None:
        raise Unauthorized()
    return user


def session_token(request: Request) -> str | None:
    return request.cookies.get(COOKIE_NAME)
