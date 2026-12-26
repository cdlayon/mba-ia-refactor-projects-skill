"""Smoke test do projeto 2 (ecommerce-api-legacy). Uso: python scripts/smoke_project2.py [base_url]
Requer o servidor iniciado com ADMIN_TOKEN=test-token."""
import sys
from smoke_lib import Smoke

s = Smoke(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000")
ADMIN = {"X-Admin-Token": "test-token"}

s.call("checkout sucesso (novo usuario)", "POST", "/api/checkout",
       {"usr": "Guilherme", "eml": "gui@fullcycle.com.br", "pwd": "senhaforte", "c_id": 2, "card": "4111222233334444"},
       keys=["msg", "enrollment_id"])
s.call("checkout usuario existente com senha correta", "POST", "/api/checkout",
       {"usr": "Leonan", "eml": "leonan@fullcycle.com.br", "pwd": "123", "c_id": 2, "card": "4999888877776666"},
       keys=["msg", "enrollment_id"])
s.call("checkout usuario existente com senha errada", "POST", "/api/checkout",
       {"usr": "Leonan", "eml": "leonan@fullcycle.com.br", "pwd": "errada", "c_id": 2, "card": "4999888877776666"}, expect=401)
s.call("checkout pagamento recusado", "POST", "/api/checkout",
       {"usr": "Joao", "eml": "joao@teste.com", "pwd": "123", "c_id": 1, "card": "5111222233334444"}, expect=400)
s.call("checkout campos faltando", "POST", "/api/checkout", {"usr": "x"}, expect=400)
s.call("checkout curso inexistente", "POST", "/api/checkout",
       {"usr": "x", "eml": "x@x.com", "c_id": 999, "card": "4111"}, expect=404)
s.call("relatorio sem token negado", "GET", "/api/admin/financial-report", expect=403)
st, rel = s.call("relatorio financeiro", "GET", "/api/admin/financial-report", headers=ADMIN)
ok = isinstance(rel, list) and len(rel) == 2 and all({"course", "revenue", "students"} <= set(c) for c in rel)
s.results.append(ok)
print(f"[{'OK  ' if ok else 'FAIL'}] relatorio tem 2 cursos com course/revenue/students")
joao_orfao = any(st_["student"] == "Joao" for c in rel for st_ in c["students"]) if isinstance(rel, list) else True
s.results.append(not joao_orfao)
print(f"[{'OK  ' if not joao_orfao else 'FAIL'}] cobranca recusada nao cria usuario/matricula")
s.call("deletar usuario sem token negado", "DELETE", "/api/users/1", expect=403)
s.call("deletar usuario", "DELETE", "/api/users/1", headers=ADMIN)
s.call("deletar usuario inexistente", "DELETE", "/api/users/999", expect=404, headers=ADMIN)
st, rel2 = s.call("relatorio apos delete", "GET", "/api/admin/financial-report", headers=ADMIN)
sem_orfaos = isinstance(rel2, list) and not any(x["student"] == "Unknown" for c in rel2 for x in c["students"])
s.results.append(sem_orfaos)
print(f"[{'OK  ' if sem_orfaos else 'FAIL'}] sem matriculas orfas ('Unknown') apos deletar usuario")
s.call("rota inexistente", "GET", "/nao-existe", expect=404)
s.finish()