# Audit Report — code-smells-project

Data da execução: 2026-12-26 · Skill: `refactor-arch` (Fase 2)

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1
Domain:        E-commerce API (produtos, usuários, pedidos, relatório de vendas)
Architecture:  Monolítica — 4 arquivos, sem separação de camadas (models.py concentra SQL + regras + serialização; app.py mistura rotas, SQL e endpoints admin)
Source files:  4 files analyzed (~664 LOC)
DB tables:     produtos, usuarios, pedidos, itens_pedido (SQLite, loja.db)
Entry point:   app.py (python app.py, porta 5000)
Routes found:  19 endpoints
================================
```

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~664 lines of code

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 4 | LOW: 4
Deprecated APIs: none detected (o uso de `app.run(debug=True)` como servidor está reportado em AP-05)

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:7, app.py:8, controllers.py:287-289, database.py:5
Description: `SECRET_KEY = "minha-chave-super-secreta-123"` fixa no código; o mesmo valor, `debug: True` e o caminho do banco são devolvidos em texto claro pelo endpoint `/health`. O caminho `loja.db` também está hardcoded em `database.py`.
Impact: Quem tiver acesso ao repositório ou chamar `/health` obtém o segredo; impossível rotacionar sem novo deploy.
Recommendation: Ler SECRET_KEY, DEBUG, DATABASE_PATH, HOST e PORT de variáveis de ambiente em `src/config/settings.py` e remover segredos do `/health` (Playbook P1).

### [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-166, models.py:174, models.py:188, models.py:192, models.py:206, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: Todas as queries são montadas por concatenação de strings (`"... WHERE email = '" + email + "' AND senha = '" + senha + "'"`, `LIKE '%" + termo + "%'`, `INSERT ... VALUES ('" + nome + "'...`). Confirmado em execução: `POST /login` com `' OR '1'='1' --` retorna 200 e autentica como admin.
Impact: Bypass de autenticação, leitura, alteração e destruição arbitrária de dados.
Recommendation: Usar placeholders `?` com parâmetros em todas as queries; montar filtros dinâmicos com lista de condições + lista de parâmetros (Playbook P2).

### [CRITICAL] God Class / God File — sem separação de camadas (AP-03)
File: models.py:1-314, app.py:47-78, controllers.py:1-292
Description: `models.py` contém CRUD de 3 domínios (produtos, usuários, pedidos), regras de negócio (cálculo de total, estoque, desconto do relatório), serialização e acesso a banco. `app.py` registra rotas, abre conexão, executa SQL direto (`reset_database`, `executar_query`) e sobe o servidor. `controllers.py` mistura todos os domínios, validação, notificações e a query de `/health`.
Impact: Impossível testar em isolamento; qualquer mudança afeta tudo.
Recommendation: Separar em `models/` (um por entidade), `controllers/` (um por domínio), `views/routes.py`, `config/`, `middlewares/` e composition root `src/app.py` (Playbook P3).

### [CRITICAL] Tratamento inseguro de senhas (AP-04)
File: models.py:105-120, models.py:122-131, models.py:79-86, models.py:95-102, database.py:75-83
Description: Senhas gravadas e comparadas em texto puro (`AND senha = '...'`); seeds com senhas legíveis (`admin123`, `123456`); `get_todos_usuarios` e `get_usuario_por_id` devolvem o campo `senha` na API (`GET /usuarios`, `GET /usuarios/<id>`).
Impact: Vazamento do banco ou de uma resposta expõe todas as credenciais.
Recommendation: Hash com `werkzeug.security.generate_password_hash`/`check_password_hash`, aplicar também nos seeds, nunca serializar a senha (Playbook P8).

### [CRITICAL] Endpoints administrativos perigosos e modo debug (AP-05)
File: app.py:47-57, app.py:59-78, app.py:8, app.py:88
Description: `POST /admin/query` executa SQL arbitrário recebido do cliente; `POST /admin/reset-db` apaga todas as tabelas sem nenhuma autenticação; `app.run(host="0.0.0.0", debug=True)` expõe o debugger Werkzeug (execução remota de código) em todas as interfaces. Exceções são devolvidas ao cliente com `str(e)`.
Impact: Qualquer cliente na rede lê/apaga o banco e pode executar código no servidor.
Recommendation: Remover `/admin/query`; proteger `/admin/reset-db` com token administrativo vindo da config; `debug`/`host` por variável de ambiente com default `False`/`127.0.0.1` (Playbook P13).

### [HIGH] Lógica de negócio no Controller / Model (AP-06)
File: controllers.py:24-62, controllers.py:64-96, controllers.py:188-220, controllers.py:237-255, models.py:133-169, models.py:256-262
Description: `criar_produto`/`atualizar_produto` validam campos, categorias permitidas e tamanhos dentro do handler; `criar_pedido` dispara "ENVIANDO EMAIL/SMS/PUSH" no controller; o model de pedidos calcula total e baixa de estoque e o relatório aplica faixas de desconto dentro da camada de persistência.
Impact: Regras não reutilizáveis nem testáveis sem HTTP/DB.
Recommendation: Validadores dedicados, serviço de notificação injetado, regra de desconto em função pura de domínio (Playbook P4, P9, P11).

### [HIGH] Estado global mutável / conexão única compartilhada (AP-07)
File: database.py:4-11
Description: `db_connection` é variável global reatribuída por `get_db()` com `global`; uma única conexão é compartilhada por todas as requisições com `check_same_thread=False`.
Impact: Condições de corrida entre threads, transações de requisições diferentes se misturam, impossível isolar testes.
Recommendation: Conexão por requisição (`flask.g` + `teardown_appcontext`) criada na app factory (Playbook P5).

### [HIGH] Acoplamento forte / sem injeção de dependência (AP-08)
File: controllers.py:3, controllers.py:264-290, app.py:4, app.py:49, app.py:66, models.py:1
Description: Controller e rotas importam e chamam `get_db()` diretamente (`health_check` e os endpoints admin executam SQL fora do model); todos os models dependem do módulo global `database`.
Impact: Não é possível trocar o banco nem testar com doubles; camadas se misturam.
Recommendation: Acesso a dados só via models; conexão obtida por provider da camada de database; composition root monta tudo (Playbook P5).

### [HIGH] Ausência de tratamento de erros centralizado (AP-09)
File: controllers.py:6-12, controllers.py:15-22, controllers.py:25-62, controllers.py:65-96, controllers.py:99-109, controllers.py:112-126, controllers.py:129-134, controllers.py:137-144, controllers.py:147-165, controllers.py:168-186, controllers.py:189-220, controllers.py:223-227, controllers.py:230-235, controllers.py:238-255, controllers.py:258-262, controllers.py:265-292, app.py:68-78
Description: O mesmo `try/except Exception as e: return jsonify({"erro": str(e)}), 500` é repetido em 17 handlers, devolvendo a mensagem interna da exceção ao cliente.
Impact: Vazamento de detalhes internos, formato de erro inconsistente, manutenção multiplicada.
Recommendation: Exceções de domínio (`ValidationError`, `NotFoundError`) e `errorhandler` global (Playbook P6).

### [HIGH] Autenticação e autorização ausentes (AP-10)
File: controllers.py:128-134, controllers.py:167-186, app.py:47-78
Description: Nenhuma rota exige credencial: listagem de usuários, pedidos de qualquer usuário, relatório de vendas e rotas `/admin/*` são públicas. O `/login` retorna os dados do usuário mas nenhum token; `SECRET_KEY` nunca é usada.
Impact: Qualquer cliente lê dados de todos os usuários e executa operações administrativas.
Recommendation: Proteger as operações administrativas com token de admin (config) e documentar a necessidade de emissão de token de sessão no login (Playbook P13).

### [MEDIUM] Queries N+1 (AP-11)
File: models.py:171-201, models.py:203-233
Description: `get_pedidos_usuario` e `get_todos_pedidos` executam uma query de itens por pedido e outra de nome de produto por item (1 + N + N×M).
Impact: Latência cresce linearmente com o volume de pedidos/itens.
Recommendation: Uma única query com `LEFT JOIN` e agrupamento em memória (Playbook P7).

### [MEDIUM] Código duplicado (AP-12)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:178-199, models.py:211-231, controllers.py:28-46, controllers.py:72-90
Description: O mapeamento row→dict de produto aparece 3 vezes e o de pedido+itens 2 vezes (cópia literal); validação de produto duplicada entre criar e atualizar.
Impact: Correção em um ponto deixa bugs nos demais (já divergiram: atualizar não valida nome nem categoria).
Recommendation: `row_to_dict` único por model e validador compartilhado (Playbook P9, P11).

### [MEDIUM] Validação de entrada ausente ou inconsistente (AP-13)
File: controllers.py:118-121, controllers.py:169-171, controllers.py:195-201, controllers.py:239-243, controllers.py:43-46, controllers.py:153-158
Description: `request.get_json()` usado sem checar `None` em `login` e `atualizar_status_pedido`; `float(preco_min)` e comparações `preco < 0` com tipos errados viram erro 500; itens do pedido sem validar `produto_id`/`quantidade`; e-mail de usuário sem validação de formato; e-mail duplicado aceito.
Impact: Entrada inválida do cliente gera 500 em vez de 400; dados inconsistentes.
Recommendation: Validadores com checagem de tipo que lançam `ValidationError` (Playbook P9).

### [MEDIUM] Integridade referencial e escrita sem transação (AP-15)
File: database.py:37-53, models.py:133-169, models.py:65-70
Description: `pedidos.usuario_id`, `itens_pedido.pedido_id/produto_id` são colunas soltas sem `FOREIGN KEY`; `criar_pedido` insere pedido, itens e baixa estoque sem `rollback` em caso de falha (e a conexão é compartilhada); `deletar_produto` não considera itens de pedido.
Impact: Pedidos parciais e registros órfãos.
Recommendation: Chaves estrangeiras com `PRAGMA foreign_keys = ON`, transação com commit/rollback no model (Playbook P10).

### [LOW] Magic numbers e strings (AP-17)
File: models.py:256-262, controllers.py:47-52, controllers.py:242, app.py:88
Description: Faixas de desconto (`10000`, `5000`, `1000`, `0.1`, `0.05`, `0.02`), tamanhos de nome (`2`, `200`), lista de categorias e lista de status inline; porta `5000` fixa.
Impact: Regra espalhada, difícil de alterar com segurança.
Recommendation: Constantes em `config/settings.py` (Playbook P11).

### [LOW] Nomenclatura ruim (AP-18)
File: controllers.py:14, controllers.py:24, controllers.py:56, models.py:24, models.py:187-191, models.py:219-223
Description: Parâmetros/variáveis chamados `id` (sombreiam o built-in), `cursor2`/`cursor3`, `prod`.
Impact: Legibilidade reduzida.
Recommendation: Nomes descritivos (`produto_id`, `itens_cursor`) (Playbook P11).

### [LOW] Código morto e imports sem uso (AP-19)
File: models.py:2, database.py:2, models.py:63, models.py:70
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca usados; funções que retornam `True` constante nunca lido.
Impact: Ruído.
Recommendation: Remover (Playbook P11).

### [LOW] print como logging (AP-20)
File: controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248-250, app.py:56, app.py:83-86
Description: Eventos de negócio e erros impressos com `print` (incluindo e-mail do usuário no login) e notificações simuladas por `print("ENVIANDO EMAIL...")`.
Impact: Sem níveis nem controle de saída; PII em stdout.
Recommendation: Módulo `logging` e serviço de notificação (Playbook P6, P11).

================================
Total: 18 findings
================================
