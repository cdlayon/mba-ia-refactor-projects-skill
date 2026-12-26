# task-manager-api (refatorado para MVC)

API de Task Manager em Python/Flask (Flask-SQLAlchemy) refatorada pela skill `refactor-arch`. O projeto já tinha camadas parciais; a refatoração preservou os diretórios existentes e moveu a lógica para onde ela pertence.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py     # popula usuários, categorias e tasks de exemplo
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (veja `.env.example` para `SECRET_KEY`, `DATABASE_URL`, `FLASK_DEBUG`, `HOST`, `PORT`).

## Estrutura

```
app.py                  # entry point + create_app() (composition root)
config.py               # env + constantes de negócio
database.py             # instância do SQLAlchemy
seed.py                 # dados de exemplo (usa create_app)
models/                 # Task (is_overdue, to_dict), User (hash seguro), Category
controllers/            # task, user, report, category: fluxo HTTP <-> services
routes/                 # apenas Blueprints -> controllers
services/               # task, user, category, report (regras e queries) + notification_service
middlewares/            # error_handler (erro único), auth (token assinado + papéis)
utils/                  # clock.py (utcnow), validators.py
```

## Mudanças que alteram o contrato (segurança)

- Respostas de usuário não incluem mais `password` (hash). Senhas novas usam hash com salt (werkzeug); hashes MD5 legados continuam válidos no login e são migrados automaticamente.
- `POST /login` devolve um token assinado (`itsdangerous`) no lugar de `fake-jwt-token-<id>`.
- `DELETE /users/<id>` exige `Authorization: Bearer <token>` de um usuário `admin`; criar ou alterar `role` (POST/PUT `/users`) também exige token de admin (401 sem token, 403 sem papel).
- Senha mínima passou de 4 para 6 caracteres. Cor de categoria deve ser `#RRGGBB`.
- Entradas de tipo inválido (ex.: `priority: "alta"`) respondem 400 em vez de 500.
- `debug` e `host` vêm de variáveis de ambiente (padrão `False` e `127.0.0.1`).
- `requirements.txt` não lista mais `marshmallow` e `requests` (não eram usadas).
- `NotificationService` continua sem ser chamado por nenhuma rota (igual ao original), agora configurável por ambiente.
