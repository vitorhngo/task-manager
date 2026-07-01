"""
Script de demonstração automática — roda sem input do usuário.
Exercita todo o fluxo MVC: Models, Controllers e retornos da View.

Execute:
    python demo.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import date, timedelta
from database import initialize_db
from controllers import UserController, TaskController

# ─── Setup ────────────────────────────────────────────────────────────────────
RESET  = "\033[0m"; BOLD = "\033[1m"; GREEN = "\033[92m"
RED    = "\033[91m"; CYAN = "\033[96m"; DIM  = "\033[2m"

def section(title): print(f"\n{BOLD}{CYAN}{'─'*50}\n  {title}\n{'─'*50}{RESET}")
def ok(msg):        print(f"  {GREEN}✓ {msg}{RESET}")
def info(msg):      print(f"  {DIM}→ {msg}{RESET}")

# ─── Inicialização ────────────────────────────────────────────────────────────
initialize_db()
uc = UserController()
tc = TaskController()

# ─── Usuários ─────────────────────────────────────────────────────────────────
section("1. Criando usuários")

res = uc.create("Maria Silva", "maria@exemplo.com")
assert res["success"], res["error"]
maria = res["data"]
ok(f"Usuária criada: {maria}")

res = uc.create("João Santos", "joao@exemplo.com")
assert res["success"], res["error"]
joao = res["data"]
ok(f"Usuário criado: {joao}")

# Tentativa duplicada deve falhar
res = uc.create("Outro", "maria@exemplo.com")
assert not res["success"]
info(f"Duplicata bloqueada corretamente: {res['error']!r}")

# ─── Tarefas ──────────────────────────────────────────────────────────────────
section("2. Criando tarefas para Maria")

r1 = tc.create(maria.id, "Estudar Python MVC", priority="high",
               due_date=date.today() + timedelta(days=3))
assert r1["success"]
t1 = r1["data"]
ok(f"Tarefa criada: {t1}")

r2 = tc.create(maria.id, "Fazer relatório semanal",
               description="Incluir gráficos de progresso",
               priority="medium",
               due_date=date.today() - timedelta(days=1))  # atrasada!
assert r2["success"]
t2 = r2["data"]
ok(f"Tarefa criada (atrasada): {t2} | is_overdue={t2.is_overdue}")

r3 = tc.create(maria.id, "Ler livro de arquitetura de software", priority="low")
assert r3["success"]
t3 = r3["data"]
ok(f"Tarefa criada: {t3}")

# ─── Listagem e filtros ───────────────────────────────────────────────────────
section("3. Listando tarefas")

res = tc.list_for_user(maria.id)
info(f"Total de tarefas de Maria: {len(res['data'])}")
for t in res["data"]:
    print(f"    #{t.id} [{t.priority_label:6}] {t.title}")

section("4. Filtrando por prioridade alta")
res = tc.list_for_user(maria.id, priority="high")
info(f"Alta prioridade: {[t.title for t in res['data']]}")

# ─── Transições de status ─────────────────────────────────────────────────────
section("5. Mudando status das tarefas")

res = tc.change_status(t1.id, "in_progress")
assert res["success"]
ok(f"#{t1.id} → {res['data'].status_label}")

res = tc.change_status(t1.id, "done")
assert res["success"]
ok(f"#{t1.id} → {res['data'].status_label}")

# Regra de negócio: concluída não pode ir para pendente
res = tc.change_status(t1.id, "pending")
assert not res["success"]
info(f"Transição inválida bloqueada: {res['error']!r}")

# ─── Atualização ──────────────────────────────────────────────────────────────
section("6. Atualizando tarefa")

res = tc.update(t2.id, title="Relatório semanal REVISADO", priority="high")
assert res["success"]
ok(f"Tarefa atualizada: {res['data']}")

# ─── Resumo ───────────────────────────────────────────────────────────────────
section("7. Resumo de tarefas de Maria")

res = tc.summary(maria.id)
for status, count in res["data"].items():
    print(f"    {status}: {count}")

# ─── Exclusão ─────────────────────────────────────────────────────────────────
section("8. Excluindo tarefa")

res = tc.delete(t3.id)
assert res["success"]
ok(res["data"])

res = tc.get_by_id(t3.id)
assert not res["success"]
info(f"Confirmado: {res['error']!r}")

# ─── Limpeza (opcional) ───────────────────────────────────────────────────────
section("9. Removendo dados de teste")
# Exclui tarefas restantes antes de remover os usuários (FK constraint)
for t in tc.list_for_user(maria.id)["data"]:
    tc.delete(t.id)
uc.delete(maria.id)
uc.delete(joao.id)
ok("Dados de teste removidos.")

print(f"\n{BOLD}{GREEN}  ✔ Demo concluída com sucesso!{RESET}\n")
