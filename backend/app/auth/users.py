"""In-memory user store.

A real deployment would back this with the Postgres `users` table already
provisioned in docker-compose; kept in-memory here so auth can be exercised
and tested without a database dependency in the request path yet.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.auth.security import hash_password, verify_password


@dataclass
class User:
    username: str
    password_hash: str
    role: str = "operator"


class UserStore:
    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        # Seed a default admin so the dashboard is usable out of the box.
        self.create("admin", "admin", role="admin")

    def create(self, username: str, password: str, role: str = "operator") -> User:
        user = User(username=username, password_hash=hash_password(password), role=role)
        self._users[username] = user
        return user

    def authenticate(self, username: str, password: str) -> User | None:
        user = self._users.get(username)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user

    def get(self, username: str) -> User | None:
        return self._users.get(username)
