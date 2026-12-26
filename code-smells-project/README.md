# code-smells-project (refatorado para MVC)

API de E-commerce em Python/Flask refatorada pela skill `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: defina as variáveis no ambiente
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado no primeiro boot, com produtos e usuários de exemplo (senhas armazenadas como hash).

## Estrutura

```
app.py                       # entry point
src/
├── app.py                   # composition root (create_app)
├── config/settings.py       # env + constantes de negócio
├── database/connection.py   # conexão por requisição, schema, seed
├── models/                  # produto, usuario, pedido, admin
├── validators/validators.py # validação de entrada
├── services/                # regras de pedido/relatório, notificações
├── controllers/             # produto, usuario, pedido, sistema
├── views/routes.py          # roteamento
└── middlewares/             # error_handler, auth (X-Admin-Token)
```

## Mudanças que alteram o contrato (segurança)

- `POST /admin/query` (SQL arbitrário) foi **removido**.
- `POST /admin/reset-db` exige o header `X-Admin-Token` igual à variável `ADMIN_TOKEN` (sem a variável, responde 403).
- `GET /usuarios` e `/usuarios/<id>` não devolvem mais o campo `senha`; `/health` não devolve mais `secret_key`, `debug` nem `db_path`.
- Criar usuário com e-mail repetido responde 409; criar pedido para usuário inexistente responde 404.
- Erros inesperados respondem `{"erro": "Erro interno do servidor"}` (detalhe só no log).
