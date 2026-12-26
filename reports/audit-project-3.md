# Audit Report — task-manager-api

Data da execução: 2026-12-26 · Skill: `refactor-arch` (Fase 2)

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3
Framework:     Flask 3.0.0 + Flask-SQLAlchemy 3.1.1
Dependencies:  flask-cors 4.0.0, marshmallow 3.20.1 (declarada, sem uso), requests 2.31.0 (declarada, sem uso), python-dotenv 1.0.0 (declarada, sem uso)
Domain:        Task Manager API (tasks, users, categories, relatórios de produtividade, login)
Architecture:  Camadas parciais — existem models/, routes/, services/ e utils/, mas as rotas concentram validação, regras de negócio e queries; services/ e utils/ estão praticamente sem uso; config hardcoded em app.py
Source files:  12 files analyzed (~969 LOC)
DB tables:     tasks, users, categories (SQLite via SQLAlchemy, instance/tasks.db)
Entry point:   app.py (python seed.py && python app.py, porta 5000)
Routes found:  22 endpoints
================================
```

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask (Flask-SQLAlchemy)
Files:   12 analyzed | ~969 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 6 | LOW: 4
Deprecated APIs: 2 detected (Query.get legado, datetime.utcnow)

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:11-13, services/notification_service.py:7-10
Description: `SECRET_KEY = 'super-secret-key-123'` e a URI do banco fixas em `app.py`; `NotificationService` traz host SMTP, usuário `taskmanager@gmail.com` e senha `'senha123'` literais no construtor.
Impact: Credenciais versionadas no repositório; sessões/tokens assinados com chave pública; rotação exige novo deploy.
Recommendation: Criar `config.py` lendo `SECRET_KEY`, `DATABASE_URL`, `SMTP_*` de variáveis de ambiente e `.env.example`; tratar as credenciais já versionadas como vazadas (Playbook P1).

### [CRITICAL] Tratamento inseguro de senhas (AP-04)
File: models/user.py:21, models/user.py:27-32, routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209, seed.py:19, seed.py:26, seed.py:33
Description: Senhas guardadas com `hashlib.md5` sem salt; `User.to_dict()` inclui o campo `password` (hash) e é devolvido por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`; senhas aceitas de 4 caracteres (`'1234'`, `'abcd'`, `'pass'` nos seeds).
Impact: Hashes MD5 são quebrados em segundos e a API os entrega a qualquer cliente.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (com migração transparente de hashes MD5 legados no login), remover `password` do `to_dict`, aumentar o mínimo de senha (Playbook P8).

### [CRITICAL] Modo debug exposto em todas as interfaces (AP-05)
File: app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo no código: o debugger interativo do Werkzeug fica acessível pela rede.
Impact: Execução remota de código no servidor por qualquer host da rede.
Recommendation: `DEBUG`, `HOST` e `PORT` por variável de ambiente com defaults `False`/`127.0.0.1`/`5000` (Playbook P13, P1).

### [HIGH] Lógica de negócio e acesso a dados dentro das rotas (AP-06)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:10-25, routes/user_routes.py:153-183
Description: Todos os handlers fazem validação, regras (cálculo de `overdue`, estatísticas, taxa de conclusão), serialização manual e queries (`Task.query`, `db.session`) diretamente; a camada `services/` não participa e os models só têm `to_dict`.
Impact: Regras não testáveis sem HTTP/DB, duplicadas entre rotas e impossíveis de reutilizar.
Recommendation: Criar `controllers/` (fluxo HTTP), `services/` (task, user, report, category) e deixar `routes/` só com roteamento; mover regras de domínio para os models (Playbook P4, P9).

### [HIGH] Acoplamento forte, sem app factory nem DI (AP-08)
File: app.py:3-6, app.py:9, app.py:30-31, seed.py:2, services/notification_service.py:6-10
Description: `app.py` cria a aplicação como singleton de módulo e executa `db.create_all()` no momento do import; `seed.py` faz `from app import app, db` e depende desse efeito colateral; `NotificationService` instancia estado (`self.notifications`) e configuração SMTP no construtor, e não é usado por nenhuma rota.
Impact: Import circular/efeitos colaterais, impossível criar app de teste com outra configuração.
Recommendation: `create_app(config)` com registro de blueprints e `db.create_all()` dentro dele; `seed.py` importando a factory; serviços recebendo configuração por injeção (Playbook P5).

### [HIGH] Ausência de tratamento de erros centralizado (AP-09)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: Doze `except:` sem tipo engolem qualquer exceção (inclusive `KeyboardInterrupt`); cada rota monta suas respostas de erro e faz rollback manual; `get_tasks` troca qualquer falha por `{'error': 'Erro interno'}` sem log; entradas inválidas fora do try (ex.: `int(priority)`) viram HTML 500 do Flask.
Impact: Falhas silenciosas, respostas de erro inconsistentes, depuração difícil.
Recommendation: Exceções de domínio + `errorhandler` global que devolve sempre `{'error': ...}` e registra a causa (Playbook P6).

### [HIGH] Autenticação e autorização falsas ou ausentes (AP-10)
File: routes/user_routes.py:210, routes/user_routes.py:52, routes/user_routes.py:71-78, routes/user_routes.py:134-151, routes/report_routes.py:157-223
Description: O login devolve `'fake-jwt-token-' + str(user.id)` (previsível e nunca validado); nenhuma rota exige autenticação; `POST /users` aceita `role: 'admin'` do cliente; `DELETE /users/<id>` apaga usuário e todas as suas tasks sem autorização.
Impact: Qualquer cliente se cria como admin, apaga usuários e acessa todos os dados.
Recommendation: Token assinado (itsdangerous, já dependência do Flask) emitido no login com `SECRET_KEY`, decorator `require_auth`/`require_role('admin')` nas operações administrativas e `role` ignorado no cadastro público (Playbook P13).

### [MEDIUM] Queries N+1 e agregações feitas em Python (AP-11)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:19-28, routes/report_routes.py:30-43, routes/report_routes.py:55-56, routes/report_routes.py:161-163, routes/task_routes.py:275-287
Description: `get_tasks` consulta `User` e `Category` por task (2N queries); `get_users` acessa `len(u.tasks)` por usuário; o resumo executa 9 `COUNT` separados, carrega todas as tasks para contar atrasadas em Python e uma query de tasks por usuário; `get_categories` faz uma contagem por categoria.
Impact: Número de queries cresce com o volume; relatório carrega a tabela inteira em memória.
Recommendation: `joinedload`/`selectinload`, `GROUP BY` para contagens por status/prioridade/usuário/categoria e filtro SQL para atrasadas (Playbook P7).

### [MEDIUM] Código duplicado e helpers existentes ignorados (AP-12)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-43, routes/report_routes.py:132-135, models/task.py:50-60, routes/task_routes.py:17-28, routes/user_routes.py:162-169, routes/user_routes.py:61, routes/user_routes.py:106, utils/helpers.py:19-23, utils/helpers.py:57-108
Description: A regra de "task atrasada" está copiada em 6 lugares enquanto `Task.is_overdue()` existe sem uso; a serialização de task é repetida à mão; o regex de e-mail aparece em 3 pontos; `process_task_data` (validação completa) existe e nunca é chamado, enquanto create/update reimplementam a validação.
Impact: Correção em um ponto deixa bugs nos outros; código morto induz a erro.
Recommendation: Usar `Task.is_overdue()`/`to_dict()`, um validador único e remover as cópias (Playbook P9, P11).

### [MEDIUM] Validação de entrada ausente ou inconsistente (AP-13)
File: routes/task_routes.py:113, routes/task_routes.py:166-171, routes/task_routes.py:182, routes/task_routes.py:260-264, routes/user_routes.py:102-103, routes/user_routes.py:125, routes/report_routes.py:196-202, routes/report_routes.py:180
Description: `priority < 1` com valor não numérico gera `TypeError` (HTTP 500 — reproduzido: `POST /tasks` com `priority: "alta"`); `int(priority)`/`int(user_id)` em `/tasks/search` sem tratamento; `PUT /categories/<id>` não checa corpo vazio (`'name' in None`); `name`/`active`/`color` sem validação de tipo ou formato; títulos não-string passam por `len()`.
Impact: Entrada inválida produz 500 em vez de 400; dados inconsistentes.
Recommendation: Validadores com checagem de tipo que lançam erro 400 (Playbook P9).

### [MEDIUM] Integridade referencial e exclusões sem cascata declarada (AP-15)
File: models/task.py:13-14, models/task.py:20-21, routes/user_routes.py:140-146, routes/report_routes.py:211-223
Description: As FKs de `tasks` não declaram `ondelete` nem o `relationship` declara `cascade`; a regra "apagar usuário apaga suas tasks" existe apenas como um loop manual em `delete_user` (perda de dados silenciosa, fora do model); `delete_category` depende do comportamento implícito do ORM (zerar `category_id` das tasks) sem declará-lo, e o SQLite não impõe FKs por padrão para quem acessa o banco por outro caminho.
Impact: Regras de integridade invisíveis e dependentes de cada rota lembrar de aplicá-las.
Recommendation: Declarar `cascade`/`ondelete` nos relationships/FKs (CASCADE para tasks do usuário, SET NULL para categoria) e executar a exclusão em um service (Playbook P10).
### [MEDIUM] Deprecated API — `Model.query.get()` (AP-16)
File: routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213
Description: `Query.get()` é API legada no SQLAlchemy 2.x (`LegacyAPIWarning`).
Impact: Warnings hoje, remoção em versões futuras.
Recommendation: `db.session.get(Model, id)` (Playbook P12).

### [MEDIUM] Deprecated API — `datetime.utcnow()` (AP-16)
File: routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-67, seed.py:69-70, seed.py:74
Description: `datetime.utcnow()` está deprecated desde o Python 3.12 (confirmado: `DeprecationWarning` ao rodar `seed.py`).
Impact: Warnings e remoção futura; datetimes naive propensos a erros.
Recommendation: Helper central `utcnow()` baseado em `datetime.now(timezone.utc)` mantendo as colunas naive existentes (Playbook P12).

### [LOW] Magic numbers e strings (AP-17)
File: routes/report_routes.py:24-28, routes/report_routes.py:129, routes/report_routes.py:180, routes/task_routes.py:96-100, routes/task_routes.py:110, routes/task_routes.py:113, routes/task_routes.py:177, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, utils/helpers.py:110-116
Description: Prioridades `1..5`, limites `3`/`200`, mínimo de senha `4`, `'#000000'` e as listas de status e papéis repetidos inline; `utils/helpers.py` define as constantes (`VALID_STATUSES`, `VALID_ROLES`…) e ninguém as usa.
Impact: Regras espalhadas e divergentes.
Recommendation: Constantes em `config`/`models` importadas por todos (Playbook P11).

### [LOW] Nomenclatura ruim (AP-18)
File: routes/report_routes.py:24-28, routes/task_routes.py:16-17, routes/user_routes.py:14-15, routes/report_routes.py:159-163
Description: Variáveis `p1..p5`, `t`, `u`, `cat`, `cat_data`, `d` e o genérico `data`.
Impact: Leitura mais difícil.
Recommendation: Nomes descritivos e estrutura de dados (dicionário prioridade → contagem) (Playbook P11).

### [LOW] Código morto e imports sem uso (AP-19)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, models/user.py:34-38, utils/helpers.py:3-7, utils/helpers.py:9-55, services/notification_service.py:4-48
Description: Imports nunca usados (`os, sys, json, time, hashlib, math`); métodos de model não usados (`validate_status`, `validate_priority`, `is_admin`); `format_date`, `calculate_percentage`, `validate_email`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`, `parse_date` em `helpers.py` e a classe `NotificationService` inteira nunca são chamados; `marshmallow`, `requests` e `python-dotenv` estão em `requirements.txt` sem uso.
Impact: Ruído e falsa impressão de funcionalidades (notificações, validação) que não existem em runtime.
Recommendation: Remover o que não é usado e reaproveitar o que for útil (Playbook P11).

### [LOW] print como logging (AP-20)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, utils/helpers.py:39-41, services/notification_service.py:21, services/notification_service.py:24
Description: Eventos e erros emitidos com `print`, sem níveis nem contexto.
Impact: Sem controle de saída/severidade.
Recommendation: Módulo `logging` configurado na factory (Playbook P6, P11).

================================
Total: 17 findings
================================
