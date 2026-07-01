"""
MODEL: User
Responsável pela lógica de dados e regras de negócio do usuário.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import re

from database.db import get_connection


@dataclass
class User:
    name: str
    email: str
    id: Optional[int] = field(default=None, repr=False)
    created_at: Optional[str] = field(default=None, repr=False)

    # ── Validação ────────────────────────────────────────────────
    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Nome não pode ser vazio.")
        if not re.match(r"[^@]+@[^@]+\.[^@]+", self.email):
            raise ValueError(f"E-mail inválido: {self.email!r}")

    # ── Persistência ─────────────────────────────────────────────
    def save(self) -> "User":
        """Insere ou atualiza o usuário no banco."""
        self.validate()
        with get_connection() as conn:
            if self.id is None:
                cur = conn.execute(
                    "INSERT INTO users (name, email) VALUES (?, ?)",
                    (self.name, self.email),
                )
                self.id = cur.lastrowid
            else:
                conn.execute(
                    "UPDATE users SET name = ?, email = ? WHERE id = ?",
                    (self.name, self.email, self.id),
                )
        return self

    def delete(self) -> None:
        if self.id is None:
            raise RuntimeError("Usuário não foi salvo ainda.")
        with get_connection() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (self.id,))
        self.id = None

    # ── Consultas ─────────────────────────────────────────────────
    @classmethod
    def find_by_id(cls, user_id: int) -> Optional["User"]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return cls._from_row(row) if row else None

    @classmethod
    def find_by_email(cls, email: str) -> Optional["User"]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        return cls._from_row(row) if row else None

    @classmethod
    def all(cls) -> list["User"]:
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY name").fetchall()
        return [cls._from_row(r) for r in rows]

    # ── Auxiliar ──────────────────────────────────────────────────
    @classmethod
    def _from_row(cls, row) -> "User":
        return cls(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            created_at=row["created_at"],
        )

    def __str__(self) -> str:
        return f"User(id={self.id}, name={self.name!r}, email={self.email!r})"
