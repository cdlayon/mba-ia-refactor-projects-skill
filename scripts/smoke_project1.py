"""Smoke test do projeto 1 (code-smells-project). Uso: python scripts/smoke_project1.py [base_url]"""
import sys
from smoke_lib import Smoke

s = Smoke(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000")

s.call("raiz", "GET", "/", keys=["mensagem", "endpoints"])
s.call("health", "GET", "/health", keys=["status", "counts"])
s.call("listar produtos", "GET", "/produtos", keys=["dados", "sucesso"])
s.call("produto por id", "GET", "/produtos/1", keys=["dados"])
s.call("produto inexistente", "GET", "/produtos/9999", expect=404)
s.call("busca", "GET", "/produtos/busca?q=mouse&preco_max=500", keys=["dados", "total"])
st, p = s.call("criar produto", "POST", "/produtos",
               {"nome": "Produto Teste", "descricao": "d", "preco": 10.5, "estoque": 3, "categoria": "geral"},
               expect=201, keys=["dados"])
novo_id = p["dados"]["id"] if isinstance(p, dict) and "dados" in p else 11
s.call("criar produto invalido", "POST", "/produtos", {"nome": "x"}, expect=400)
s.call("atualizar produto", "PUT", f"/produtos/{novo_id}",
       {"nome": "Produto Teste 2", "preco": 12, "estoque": 5, "categoria": "geral"}, keys=["sucesso"])
s.call("deletar produto", "DELETE", f"/produtos/{novo_id}", keys=["sucesso"])
s.call("deletar inexistente", "DELETE", "/produtos/9999", expect=404)
s.call("listar usuarios", "GET", "/usuarios", keys=["dados"])
s.call("usuario por id", "GET", "/usuarios/1", keys=["dados"])
s.call("usuario inexistente", "GET", "/usuarios/9999", expect=404)
s.call("criar usuario", "POST", "/usuarios", {"nome": "Teste", "email": "t@t.com", "senha": "abc123"}, expect=201)
s.call("criar usuario invalido", "POST", "/usuarios", {"nome": "x"}, expect=400)
s.call("login ok", "POST", "/login", {"email": "joao@email.com", "senha": "123456"}, keys=["dados"])
s.call("login errado", "POST", "/login", {"email": "joao@email.com", "senha": "errada"}, expect=401)
s.call("SQLi no login bloqueado", "POST", "/login", {"email": "' OR '1'='1' --", "senha": "x"}, expect=401)
s.call("criar pedido", "POST", "/pedidos",
       {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}, {"produto_id": 2, "quantidade": 2}]},
       expect=201, keys=["dados"])
s.call("pedido sem itens", "POST", "/pedidos", {"usuario_id": 2, "itens": []}, expect=400)
s.call("pedido estoque insuficiente", "POST", "/pedidos",
       {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 9999}]}, expect=400)
s.call("listar pedidos", "GET", "/pedidos", keys=["dados"])
s.call("pedidos do usuario", "GET", "/pedidos/usuario/2", keys=["dados"])
s.call("atualizar status", "PUT", "/pedidos/1/status", {"status": "aprovado"}, keys=["sucesso"])
s.call("status invalido", "PUT", "/pedidos/1/status", {"status": "xyz"}, expect=400)
s.call("relatorio vendas", "GET", "/relatorios/vendas", keys=["dados"])
st, health = s.call("health sem segredos", "GET", "/health")
s.results.append("secret_key" not in health and "debug" not in health)
print(f"[{'OK  ' if s.results[-1] else 'FAIL'}] health nao expoe secret_key/debug")
s.call("/admin/query removido", "POST", "/admin/query", {"sql": "SELECT 1"}, expect=404)
s.call("reset-db sem token negado", "POST", "/admin/reset-db", expect=403)
s.call("reset-db com token", "POST", "/admin/reset-db", expect=200, headers={"X-Admin-Token": "test-token"})
s.finish()

