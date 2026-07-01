"""
CONTROLLER: TaskController
Orquestra todas as operações de negócio relacionadas a tarefas.
"""
from __future__ import annotations
from datetime import date
from typing import Optional

from models.task import Task
from models.user import User


class TaskController:
    """Controla o ciclo de vida das tarefas (CRUD + mudanças de status)."""

    # ── Criação ───────────────────────────────────────────────────
    def create(
        self,
        user_id: int,
        title: str,
        description: str = "",
        priority: str = "medium",
        category_id: Optional[int] = None,
        due_date: Optional[date] = None,
    ) -> dict:
        if User.find_by_id(user_id) is None:
            return {"success": False, "error": f"Usuário #{user_id} não encontrado."}
        try:
            task = Task(
                title=title.strip(),
                user_id=user_id,
                description=description.strip(),
                priority=priority,
                category_id=category_id,
                due_date=due_date,
            ).save()
            return {"success": True, "data": task}
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

    # ── Leitura ───────────────────────────────────────────────────
    def get_by_id(self, task_id: int) -> dict:
        task = Task.find_by_id(task_id)
        if task is None:
            return {"success": False, "error": f"Tarefa #{task_id} não encontrada."}
        return {"success": True, "data": task}

    def list_for_user(
        self,
        user_id: int,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category_id: Optional[int] = None,
    ) -> dict:
        if User.find_by_id(user_id) is None:
            return {"success": False, "error": f"Usuário #{user_id} não encontrado."}
        tasks = Task.all_for_user(
            user_id, status=status, priority=priority, category_id=category_id
        )
        return {"success": True, "data": tasks}

    def summary(self, user_id: int) -> dict:
        if User.find_by_id(user_id) is None:
            return {"success": False, "error": f"Usuário #{user_id} não encontrado."}
        return {"success": True, "data": Task.summary_for_user(user_id)}

    # ── Atualização ───────────────────────────────────────────────
    def update(self, task_id: int, **fields) -> dict:
        task = Task.find_by_id(task_id)
        if task is None:
            return {"success": False, "error": f"Tarefa #{task_id} não encontrada."}
        allowed = {"title", "description", "priority", "category_id", "due_date"}
        for key, value in fields.items():
            if key in allowed:
                setattr(task, key, value)
        try:
            task.save()
            return {"success": True, "data": task}
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

    # ── Transições de status ──────────────────────────────────────
    def change_status(self, task_id: int, new_status: str) -> dict:
        """Aplica regras de transição de status antes de persistir."""
        task = Task.find_by_id(task_id)
        if task is None:
            return {"success": False, "error": f"Tarefa #{task_id} não encontrada."}

        # Regra: tarefa concluída só pode voltar a 'in_progress'
        if task.status == "done" and new_status == "pending":
            return {
                "success": False,
                "error": "Tarefa concluída não pode voltar para 'Pendente' diretamente.",
            }

        task.status = new_status
        try:
            task.save()
            return {"success": True, "data": task}
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

    # ── Remoção ───────────────────────────────────────────────────
    def delete(self, task_id: int) -> dict:
        task = Task.find_by_id(task_id)
        if task is None:
            return {"success": False, "error": f"Tarefa #{task_id} não encontrada."}
        task.delete()
        return {"success": True, "data": f"Tarefa #{task_id} removida com sucesso."}
