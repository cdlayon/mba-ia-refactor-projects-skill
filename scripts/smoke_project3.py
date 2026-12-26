"""Smoke test do projeto 3 (task-manager-api). Uso: python scripts/smoke_project3.py [base_url]
Pressupoe banco populado por `python seed.py` (3 usuarios, 4 categorias, 10 tasks)."""
import sys
from smoke_lib import Smoke

s = Smoke(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000")


def check(label, cond):
    s.results.append(bool(cond))
    print(f"[{'OK  ' if cond else 'FAIL'}] {label}")


s.call("raiz", "GET", "/", keys=["message", "version"])
s.call("health", "GET", "/health", keys=["status", "timestamp"])

# --- tasks
st, tasks = s.call("listar tasks", "GET", "/tasks")
check("listar tasks devolve 10 itens com user_name/category_name/overdue",
      isinstance(tasks, list) and len(tasks) == 10 and all({"user_name", "category_name", "overdue", "tags"} <= set(t) for t in tasks))
check("task 1 vencida (overdue=True) e task 3 concluida (overdue=False)",
      isinstance(tasks, list) and tasks[0]["overdue"] is True and tasks[2]["overdue"] is False)
s.call("task por id", "GET", "/tasks/1", keys=["id", "title", "overdue"])
s.call("task inexistente", "GET", "/tasks/9999", expect=404)
st, nova = s.call("criar task", "POST", "/tasks",
                  {"title": "Task de teste", "description": "d", "priority": 2, "user_id": 1, "category_id": 1,
                   "due_date": "2030-01-31", "tags": ["a", "b"]}, expect=201, keys=["id", "tags"])
nid = nova["id"] if isinstance(nova, dict) and "id" in nova else 11
s.call("criar task titulo curto", "POST", "/tasks", {"title": "ab"}, expect=400)
s.call("criar task prioridade invalida", "POST", "/tasks", {"title": "Titulo ok", "priority": 9}, expect=400)
s.call("criar task prioridade tipo errado", "POST", "/tasks", {"title": "Titulo ok", "priority": "alta"}, expect=400)
s.call("criar task usuario inexistente", "POST", "/tasks", {"title": "Titulo ok", "user_id": 999}, expect=404)
s.call("criar task data invalida", "POST", "/tasks", {"title": "Titulo ok", "due_date": "31/01/2030"}, expect=400)
s.call("atualizar task", "PUT", f"/tasks/{nid}", {"status": "done", "title": "Task atualizada"}, keys=["id", "status"])
s.call("atualizar task status invalido", "PUT", f"/tasks/{nid}", {"status": "xyz"}, expect=400)
s.call("buscar tasks", "GET", "/tasks/search?q=API&status=pending", )
s.call("stats", "GET", "/tasks/stats", keys=["total", "pending", "overdue", "completion_rate"])
s.call("deletar task", "DELETE", f"/tasks/{nid}")
s.call("deletar task inexistente", "DELETE", "/tasks/9999", expect=404)

# --- users
st, users = s.call("listar usuarios", "GET", "/users")
check("usuarios nao expoem password", isinstance(users, list) and all("password" not in u for u in users))
check("usuarios trazem task_count", isinstance(users, list) and all("task_count" in u for u in users))
st, u1 = s.call("usuario por id", "GET", "/users/1", keys=["id", "tasks"])
check("usuario por id nao expoe password", isinstance(u1, dict) and "password" not in u1)
s.call("usuario inexistente", "GET", "/users/9999", expect=404)
st, novo = s.call("criar usuario", "POST", "/users", {"name": "Teste", "email": "teste@email.com", "password": "senha-forte-1"}, expect=201)
check("criar usuario nao devolve password", isinstance(novo, dict) and "password" not in novo)
uid = novo["id"] if isinstance(novo, dict) and "id" in novo else 4
s.call("criar usuario email duplicado", "POST", "/users", {"name": "Teste", "email": "teste@email.com", "password": "senha-forte-1"}, expect=409)
s.call("criar usuario email invalido", "POST", "/users", {"name": "T", "email": "invalido", "password": "senha-forte-1"}, expect=400)
s.call("atualizar usuario", "PUT", f"/users/{uid}", {"name": "Teste 2"}, keys=["id", "name"])
s.call("tasks do usuario", "GET", "/users/1/tasks")
st, lg0 = s.call("login ok", "POST", "/login", {"email": "joao@email.com", "password": "1234"}, keys=["message", "user", "token"])
check("login nao devolve hash de senha", isinstance(lg0, dict) and "password" not in lg0.get("user", {}))
s.call("login senha errada", "POST", "/login", {"email": "joao@email.com", "password": "zzzz"}, expect=401)
st, lg = s.call("login admin", "POST", "/login", {"email": "joao@email.com", "password": "1234"}, keys=["token"])
admin = {"Authorization": "Bearer " + lg["token"]} if isinstance(lg, dict) and "token" in lg else {}
check("token nao e mais o fake-jwt previsivel", isinstance(lg, dict) and not str(lg.get("token", "")).startswith("fake-jwt-token"))
s.call("deletar usuario sem token negado", "DELETE", f"/users/{uid}", expect=401)
s.call("criar admin sem token negado", "POST", "/users",
       {"name": "Evil", "email": "evil@email.com", "password": "senha-forte-1", "role": "admin"}, expect=401)
s.call("deletar usuario (admin)", "DELETE", f"/users/{uid}", headers=admin)

# --- reports / categories
st, resumo = s.call("relatorio resumo", "GET", "/reports/summary", keys=["overview", "tasks_by_status", "tasks_by_priority", "overdue", "user_productivity"])
check("resumo: 10 tasks, 3 usuarios, 4 categorias",
      isinstance(resumo, dict) and resumo["overview"] == {"total_tasks": 10, "total_users": 3, "total_categories": 4})
s.call("relatorio por usuario", "GET", "/reports/user/1", keys=["user", "statistics"])
s.call("relatorio usuario inexistente", "GET", "/reports/user/9999", expect=404)
st, cats = s.call("listar categorias", "GET", "/categories")
check("categorias trazem task_count", isinstance(cats, list) and all("task_count" in c for c in cats))
st, cat = s.call("criar categoria", "POST", "/categories", {"name": "QA", "color": "#123456"}, expect=201)
cid = cat["id"] if isinstance(cat, dict) and "id" in cat else 5
s.call("criar categoria sem nome", "POST", "/categories", {"color": "#123456"}, expect=400)
s.call("atualizar categoria", "PUT", f"/categories/{cid}", {"name": "QA 2"}, keys=["id", "name"])
s.call("deletar categoria", "DELETE", f"/categories/{cid}")
s.call("deletar categoria inexistente", "DELETE", "/categories/9999", expect=404)
s.finish()