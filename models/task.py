"""
MODEL: Task
Responsável pela lógica de dados e regras de negócio de tarefas.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from datetime import date

from database.db import get_connection


VALID_STATUSES  = ("pending", "in_progress", "done")
VALID_PRIORITIES = ("low", "medium", "high")

STATUS_LABELS = {
    "pending":      "Pendente",
    "in_progress":  "Em andamento",
    "done":         "Concluída",
}
PRIORITY_LABELS = {
    "low":    "Baixa",
    "medium": "Média",
    "high":   "Alta",
}


@dataclass
class Task:
    title: str
    user_id: int
    description: str = ""
    status: str = "pending"
    priority: str = "medium"
    category_id: Optional[int] = None
    due_date: Optional[date] = None
    id: Optional[int] = field(default=None, repr=False)
    created_at: Optional[str] = field(default=None, repr=False)
    updated_at: Optional[str] = field(default=None, repr=False)

    # ── Validação ────────────────────────────────────────────────
    def validate(self) -> None:
        if not self.title.strip():
            raise ValueError("Título não pode ser vazio.")
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Status inválido: {self.status!r}. Use: {VALID_STATUSES}")
        if self.priority not in VALID_PRIORITIES:
            raise ValueError(f"Prioridade inválida: {self.priority!r}. Use: {VALID_PRIORITIES}")

    # ── Propriedades de conveniência ──────────────────────────────
    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def priority_label(self) -> str:
        return PRIORITY_LABELS.get(self.priority, self.priority)

    @property
    def is_overdue(self) -> bool:
        return (
            self.due_date is not None
            and self.status != "done"
            and self.due_date < date.today()
        )

    # ── Persistência ─────────────────────────────────────────────
    def save(self) -> "Task":
        """Insere ou atualiza a tarefa no banco."""
        self.validate()
        due = self.due_date.isoformat() if self.due_date else None
        with get_connection() as conn:
            if self.id is None:
                cur = conn.execute(
                    """INSERT INTO tasks
                       (title, description, status, priority, user_id, category_id, due_date)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (self.title, self.description, self.status, self.priority,
                     self.user_id, self.category_id, due),
                )
                self.id = cur.lastrowid
            else:
                conn.execute(
                    """UPDATE tasks SET
                       title=?, description=?, status=?, priority=?,
                       user_id=?, category_id=?, due_date=?
                       WHERE id=?""",
                    (self.title, self.description, self.status, self.priority,
                     self.user_id, self.category_id, due, self.id),
                )
        return self

    def delete(self) -> None:
        if self.id is None:
            raise RuntimeError("Tarefa não foi salva ainda.")
        with get_connection() as conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (self.id,))
        self.id = None

    # ── Consultas ─────────────────────────────────────────────────
    @classmethod
    def find_by_id(cls, task_id: int) -> Optional["Task"]:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        return cls._from_row(row) if row else None

    @classmethod
    def all_for_user(
        cls,
        user_id: int,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category_id: Optional[int] = None,
    ) -> list["Task"]:
        query = "SELECT * FROM tasks WHERE user_id = ?"
        params: list = [user_id]
        if status:
            query += " AND status = ?"
            params.append(status)
        if priority:
            query += " AND priority = ?"
            params.append(priority)
        if category_id:
            query += " AND category_id = ?"
            params.append(category_id)
        query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, due_date"

        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [cls._from_row(r) for r in rows]

    @classmethod
    def summary_for_user(cls, user_id: int) -> dict:
        """Retorna contagens por status para um usuário."""
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) as total FROM tasks WHERE user_id=? GROUP BY status",
                (user_id,),
            ).fetchall()
        return {r["status"]: r["total"] for r in rows}

    # ── Auxiliar ──────────────────────────────────────────────────
    @classmethod
    def _from_row(cls, row) -> "Task":
        due = None
        if row["due_date"]:
            due = date.fromisoformat(row["due_date"])
        return cls(
            id=row["id"],
            title=row["title"],
            description=row["description"] or "",
            status=row["status"],
            priority=row["priority"],
            user_id=row["user_id"],
            category_id=row["category_id"],
            due_date=due,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def __str__(self) -> str:
        return (
            f"Task(id={self.id}, title={self.title!r}, "
            f"status={self.status_label!r}, priority={self.priority_label!r})"
        )
