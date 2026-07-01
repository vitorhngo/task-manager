"""
VIEW: ConsoleView
Responsável exclusivamente pela apresentação — nunca toca em Models diretamente.
Toda operação passa pelo Controller.
"""
from __future__ import annotations
from datetime import date
from typing import Optional
from subprocess import run
import getpass
import platform

from controllers.user_controller import UserController
from controllers.task_controller import TaskController
from models.category import Category


# ── Helpers de formatação ─────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
DIM    = "\033[2m"

PRIORITY_COLORS = {"high": RED, "medium": YELLOW, "low": GREEN}
STATUS_ICONS    = {"pending": "○", "in_progress": "◑", "done": "●"}


def _header(title: str) -> None:
    print(f"\n{BOLD}{CYAN}{'═' * 52}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'═' * 52}{RESET}")


def _ok(msg: str) -> None:
    print(f"{GREEN}  ✓ {msg}{RESET}")


def _err(msg: str) -> None:
    print(f"{RED}  ✗ {msg}{RESET}")


def _ask(prompt: str, default: str = "") -> str:
    result = input(f"  {CYAN}▸{RESET} {prompt}: ").strip()
    return result if result else default


def _ask_date(prompt: str) -> Optional[date]:
    raw = _ask(f"{prompt} (AAAA-MM-DD, Enter para pular)")
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        _err("Data inválida, campo ignorado.")
        return None

def _options(options: list[str]) -> None:
    for i, opt in enumerate(options, 1):
        print(f"    {DIM}[{i}]{RESET} {opt}")

def _pick(prompt: str, options: list[str], default: Optional[str]) -> Optional[str]:
    hint = f"(Enter = {default.capitalize()})" if default else ""
    while True:
        raw = _ask(f"{prompt} {DIM}{hint}{RESET}")
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        elif raw.isdigit():# and int(raw) > len(options) or int(raw) < 0:
            _err("Escolha um número válido.")
        else:
            return default


# ── Classe principal da View ──────────────────────────────────────────────────

class ConsoleView:
    def __init__(self) -> None:
        self.user_ctrl = UserController()
        self.task_ctrl = TaskController()
        self._active_user_id: Optional[int] = None

    # ── Loop principal ────────────────────────────────────────────
    def run(self) -> None:
        _header("Task Manager — MVC em Python")
        while True:
            if self._active_user_id is None:
                self._menu_auth()
            else:
                self._menu_main()

    def _menu_auth(self) -> None:
        print(f"\n{BOLD}  Bem-vindo! O que deseja fazer?{RESET}")
        print(f"  {DIM}[1]{RESET} Criar conta")
        print(f"  {DIM}[2]{RESET} Entrar com ID de usuário")
        print(f"  {DIM}[0]{RESET} Sair")
        opt = _ask("Opção")
        if opt == "1":
            self._create_user()
        elif opt == "2":
            self._login()
        elif opt == "0":
            print("\n  Até logo!\n")
            raise SystemExit
        self._clear_screen()

    def _menu_main(self) -> None:
        res = self.user_ctrl.get_by_id(self._active_user_id)
        user = res["data"]
        summary = self.task_ctrl.summary(self._active_user_id).get("data", {})
        pending   = summary.get("pending", 0)
        progress  = summary.get("in_progress", 0)
        done      = summary.get("done", 0)

        _header(f"Olá, {user.name}!")
        print(f"  {DIM}Tarefas:{RESET}  {YELLOW}○ {pending} pendente(s){RESET}  "
              f"{CYAN}◑ {progress} em andamento{RESET}  {GREEN}● {done} concluída(s){RESET}")
        print()
        print(f"  {DIM}[1]{RESET} Listar tarefas")
        print(f"  {DIM}[2]{RESET} Nova tarefa")
        print(f"  {DIM}[3]{RESET} Atualizar tarefa")
        print(f"  {DIM}[4]{RESET} Mudar status")
        print(f"  {DIM}[5]{RESET} Excluir tarefa")
        print(f"  {DIM}[6]{RESET} Trocar de usuário")
        print(f"  {DIM}[0]{RESET} Sair")

        opt = _ask("Opção")
        self._clear_screen()
        actions = {
            "1": self._list_tasks,
            "2": self._create_task,
            "3": self._update_task,
            "4": self._change_status,
            "5": self._delete_task,
            "6": self._logout,
            "0": self._exit,
        }
        actions.get(opt, lambda: _err("Opção inválida."))()
        self._back()
        self._clear_screen()

    def _back(self) -> None:
        getpass.getpass(f"\n{BOLD}{CYAN}  Aperte ENTER para Voltar{RESET}\r ")

    def _clear_screen(self) -> None:
        try:
            command = "cls" if platform.system() == "Windows" else "clear"
            run(command, shell=True, check=True)
        except Exception as e:
            print(f"Erro ao limpar terminal: {e}")

    # ── Usuário ───────────────────────────────────────────────────
    def _create_user(self) -> None:
        _header("Criar conta")
        name  = _ask("Nome completo")
        email = _ask("E-mail")
        res = self.user_ctrl.create(name, email)
        if res["success"]:
            _ok(f"Conta criada! ID: {res['data'].id}")
            self._active_user_id = res["data"].id
        else:
            _err(res["error"])

    def _login(self) -> None:
        raw = _ask("ID do usuário")
        if not raw.isdigit():
            _err("ID inválido.")
            return
        res = self.user_ctrl.get_by_id(int(raw))
        if res["success"]:
            self._active_user_id = res["data"].id
            _ok(f"Bem-vindo(a), {res['data'].name}!")
        else:
            _err(res["error"])

    def _logout(self) -> None:
        self._active_user_id = None

    def _exit(self) -> None:
        print("\n  Até logo!\n")
        raise SystemExit

    # ── Tarefas ───────────────────────────────────────────────────
    def _list_tasks(self) -> None:
        _header("Suas tarefas")
        print(f"  Filtrar por status?")

        _options(["Todos", "Pendente", "Em andamento", "Concluída"])
        status_opt = _pick("Escolha", ["todos", "pending", "in_progress", "done"], "todos")
        status = None if status_opt == "todos" else status_opt

        res = self.task_ctrl.list_for_user(self._active_user_id, status=status)
        if not res["success"]:
            _err(res["error"])
            return
        tasks = res["data"]
        if not tasks:
            print(f"\n  {DIM}Nenhuma tarefa encontrada.{RESET}")
            return

        print()
        for t in tasks:
            pcolor  = PRIORITY_COLORS.get(t.priority, RESET)
            icon    = STATUS_ICONS.get(t.status, "?")
            overdue = f" {RED}[ATRASADA]{RESET}" if t.is_overdue else ""
            due_str = f" · vence {t.due_date}" if t.due_date else ""
            print(
                f"  {DIM}#{t.id:>3}{RESET}  {icon} {BOLD}{t.title}{RESET}"
                f"{overdue}  {pcolor}[{t.priority_label}]{RESET}{due_str}"
            )
            if t.description:
                print(f"       {DIM}{t.description[:60]}...{RESET}" if len(t.description) > 60
                      else f"       {DIM}{t.description}{RESET}")

    def _create_task(self) -> None:
        _header("Nova tarefa")
        title       = _ask("Título")
        description = _ask("Descrição (opcional)")
        _options(["Baixa", "Média", "Alta"])
        priority    = _pick("Prioridade", ["low", "medium", "high"], "low")
        due_date    = _ask_date("Data de vencimento")

        cats = Category.all()
        cat_id = None
        if cats:
            print(f"\n  Categorias disponíveis:")
            cat_names = ["(sem categoria)"] + [c.name for c in cats]
            chosen = _pick("Categoria", cat_names, "")
            if chosen != "(sem categoria)":
                cat_id = next(c.id for c in cats if c.name == chosen)

        res = self.task_ctrl.create(
            user_id=self._active_user_id,
            title=title,
            description=description,
            priority=priority,
            category_id=cat_id,
            due_date=due_date,
        )
        if res["success"]:
            _ok(f"Tarefa #{res['data'].id} criada: {res['data'].title!r}")
        else:
            _err(res["error"])

    def _update_task(self) -> None:
        _header("Atualizar tarefa")
        raw = _ask("ID da tarefa")
        if not raw.isdigit():
            _err("ID inválido.")
            return
        res = self.task_ctrl.get_by_id(int(raw))
        if not res["success"]:
            _err(res["error"])
            return
        t = res["data"]
        print(f"\n  Editando: {BOLD}{t.title}{RESET} (Enter = manter atual)")
        title  = _ask(f"Novo título [{t.title}]") or t.title
        desc   = _ask(f"Nova descrição [{t.description or '—'}]") or t.description
        _options(["Baixa", "Média", "Alta"])
        prio   = _pick("Nova prioridade", ["low", "medium", "high"], "low")
        due    = _ask_date("Nova data de vencimento")

        upd = self.task_ctrl.update(t.id, title=title, description=desc,
                                    priority=prio, due_date=due or t.due_date)
        if upd["success"]:
            _ok(f"Tarefa #{t.id} atualizada.")
        else:
            _err(upd["error"])

    def _change_status(self) -> None:
        _header("Mudar status")
        raw = _ask("ID da tarefa")
        if not raw.isdigit():
            _err("ID inválido.")
            return
        _options(["Pendente", "Em andamento", "Concluída"])
        new_status = _pick("Novo status", ["pending", "in_progress", "done"], "pending")
        res = self.task_ctrl.change_status(int(raw), new_status)
        if res["success"]:
            _ok(f"Status atualizado para '{res['data'].status_label}'.")
        else:
            _err(res["error"])

    def _delete_task(self) -> None:
        _header("Excluir tarefa")
        raw = _ask("ID da tarefa")
        if not raw.isdigit():
            _err("ID inválido.")
            return
        confirm = _ask("Tem certeza? (s/N)").lower()
        if confirm != "s":
            print(f"  {DIM}Operação cancelada.{RESET}")
            return
        res = self.task_ctrl.delete(int(raw))
        if res["success"]:
            _ok(res["data"])
        else:
            _err(res["error"])
