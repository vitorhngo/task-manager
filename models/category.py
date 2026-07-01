"""
MODEL: Category
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from database.db import get_connection


@dataclass
class Category:
    name: str
    color: str = "#6366f1"
    id: Optional[int] = field(default=None, repr=False)

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Nome da categoria não pode ser vazio.")

    def save(self) -> "Category":
        self.validate()
        with get_connection() as conn:
            if self.id is None:
                cur = conn.execute(
                    "INSERT INTO categories (name, color) VALUES (?, ?)",
                    (self.name, self.color),
                )
                self.id = cur.lastrowid
            else:
                conn.execute(
                    "UPDATE categories SET name=?, color=? WHERE id=?",
                    (self.name, self.color, self.id),
                )
        return self

    @classmethod
    def all(cls) -> list["Category"]:
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
        return [cls(id=r["id"], name=r["name"], color=r["color"]) for r in rows]

    @classmethod
    def find_by_id(cls, cat_id: int) -> Optional["Category"]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM categories WHERE id=?", (cat_id,)
            ).fetchone()
        return cls(id=row["id"], name=row["name"], color=row["color"]) if row else None

    def __str__(self) -> str:
        return f"Category(id={self.id}, name={self.name!r})"
