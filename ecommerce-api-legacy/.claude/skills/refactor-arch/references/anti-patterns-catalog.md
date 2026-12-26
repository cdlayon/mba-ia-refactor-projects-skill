# Catálogo de Anti-Patterns (Fase 2)

Cada entrada tem: **ID**, **severidade**, **sinais de detecção** (acionáveis, com exemplos por stack), **impacto** e **playbook** (padrão `P#` de `refactoring-playbook.md`).

## Escala de severidade

| Severidade | Definição |
|---|---|
| **CRITICAL** | Falha grave de arquitetura ou segurança: expõe dados/credenciais, permite injeção/execução arbitrária, ou viola totalmente a separação de responsabilidades (God Class: DB + regras + rotas no mesmo lugar). |
| **HIGH** | Violação forte de MVC/SOLID que dificulta manutenção e testes: regra de negócio no controller/rota, acoplamento sem DI, estado global mutável, ausência de tratamento de erro centralizado. |
| **MEDIUM** | Padronização, duplicação, performance moderada: N+1, validação ausente, callback hell, integridade referencial, APIs deprecated. |
| **LOW** | Legibilidade: magic numbers/strings, nomes ruins, código morto, `print`/`console.log` como log. |

**Regra de desempate:** se um problema encaixa em duas severidades, use a maior. Em caso de dúvida entre "existe mas não é explorável" e "explorável", classifique pela exploração possível (ex.: chave "de teste" hardcoded em arquivo de produção continua CRITICAL).

---

## CRITICAL

### AP-01 — Credenciais e segredos hardcoded
- **Sinais:** literais atribuídos a nomes como `SECRET_KEY`, `password`, `pass`, `pwd`, `token`, `api_key`, `apikey`, `secret`, `dbPass`, `*_KEY`; strings com prefixos `pk_live_`, `sk_`, `AKIA`, `ghp_`; usuário/senha SMTP/DB no código; segredos retornados em respostas (ex.: `/health` devolvendo `secret_key`).
- **Busca:** `grep -nEi "(secret|password|passwd|pwd|token|api_?key|pass)\s*[:=]\s*['\"][^'\"]+['\"]"`.
- **Impacto:** vazamento via repositório; impossível rotacionar sem deploy.
- **Playbook:** P1.

### AP-02 — SQL Injection (concatenação/interpolação em queries)
- **Sinais:** `execute("... " + var)`, `execute(f"... {var}")`, `"..." % var` dentro de `execute`, template literal com `${}` dentro de `db.run/get/all/query`, `.format()` em SQL, `text(f"...")`, `LIKE '%" + termo + "%'`.
- **Busca:** `grep -nE "execute\(.*(\+|f\"|f'|%s|\.format)"`, `grep -nE "(run|get|all|query)\(\s*\`.*\\$\{"`.
- **Impacto:** leitura/alteração/destruição arbitrária de dados; bypass de login (`' OR '1'='1`).
- **Playbook:** P2.

### AP-03 — God Class / God File (sem separação de camadas)
- **Sinais:** um arquivo/classe com **3 ou mais** responsabilidades entre: rotas/HTTP, validação, regra de negócio, SQL/ORM, formatação, envio de notificação, bootstrap de banco; `models.py` com CRUD de várias entidades + relatório; classe `*Manager`/`*Helper`/`*Service` que cria o banco, registra rotas e implementa checkout; arquivo com > ~250 linhas misturando camadas; rotas declaradas dentro de método de classe de domínio.
- **Impacto:** impossível testar isoladamente; toda mudança afeta tudo.
- **Playbook:** P3 (+ P4, P5).

### AP-04 — Tratamento inseguro de senhas
- **Sinais:** senha armazenada/comparada em texto puro (`WHERE senha = '...'`, `pass = "123"` em seed); hash fraco (`md5`, `sha1`, `hashlib.md5`); "criptografia" caseira (função que faz base64/loop e trunca); hash sem salt; senha default (`p || "123456"`); senha/hash devolvido nas respostas da API (`to_dict` com `password`, listagem com `senha`).
- **Impacto:** comprometimento total de contas em caso de vazamento do banco ou de resposta.
- **Playbook:** P8.

### AP-05 — Endpoints administrativos/perigosos expostos
- **Sinais:** rota que executa SQL/comando recebido do cliente (`/admin/query`, `exec`, `eval`, `subprocess` com input); rota destrutiva sem autenticação (`/admin/reset-db`, `DELETE FROM` em massa); `debug=True` / `DEBUG=True` fixo em código de produção (console Werkzeug = RCE); `host="0.0.0.0"` com debug; CORS `*` irrestrito com credenciais; stack trace / `str(e)` devolvido ao cliente.
- **Impacto:** execução arbitrária, destruição de dados, vazamento de internals.
- **Playbook:** P13 (+ P1, P6).

---

## HIGH

### AP-06 — Lógica de negócio no Controller/Rota (Fat Controller)
- **Sinais:** handler de rota com > ~30 linhas; handler que faz validação extensa + regra (descontos, cálculo de total, verificação de estoque, status overdue) + acesso a dados + montagem de resposta; queries/ORM (`Task.query`, `db.session`, `db.run`) diretamente em arquivos de rotas; `if status != 'done' and ...` repetido na rota; ocorrência de `print("ENVIANDO EMAIL...")` (efeitos colaterais) no handler.
- **Impacto:** regra não reutilizável nem testável sem HTTP.
- **Playbook:** P4 (+ P9).

### AP-07 — Estado global mutável
- **Sinais:** `global x` em função; variável de módulo reatribuída (`db_connection = None` + `get_db()` que a preenche); caches/contadores em módulo (`let globalCache = {}`, `totalRevenue`, listas `self.notifications` em singleton); conexão única compartilhada entre requisições/threads (`check_same_thread=False`).
- **Impacto:** race conditions, vazamento de estado entre testes e requisições, impossibilidade de escalar.
- **Playbook:** P5.

### AP-08 — Acoplamento forte / sem Injeção de Dependência
- **Sinais:** dependências instanciadas dentro do construtor/função (`this.db = new sqlite3.Database(...)` em `AppManager`); módulos importando diretamente `get_db()` global em todo lugar; serviço com configuração SMTP/credenciais no `__init__`; `from app import app` em scripts auxiliares causando import circular; entity chamando infraestrutura.
- **Impacto:** impossível trocar implementação/mocar em teste.
- **Playbook:** P5 (+ P1).

### AP-09 — Ausência de tratamento de erros centralizado
- **Sinais:** o mesmo bloco `try/except Exception as e: return jsonify({"erro": str(e)}), 500` repetido em ≥ 3 handlers; `except:` sem tipo (bare except); callbacks que ignoram `err` (`(err) => { res.send("ok") }`); respostas de erro em formatos diferentes (`send("Erro DB")`, `json({error})`); `print` de erro no lugar de log estruturado.
- **Impacto:** erros engolidos, formato inconsistente, vazamento de detalhes internos.
- **Playbook:** P6.

### AP-10 — Autenticação/autorização ausente ou falsa
- **Sinais:** token fake (`'fake-jwt-token-' + id`); rotas administrativas/financeiras sem verificação de papel/credencial (`/api/admin/financial-report`, `DELETE /users/:id`); campo `role` aceito do cliente na criação de usuário sem restrição; login sem rate limit; `SECRET_KEY` nunca usada.
- **Impacto:** qualquer cliente acessa dados financeiros e apaga usuários.
- **Playbook:** P13.

---

## MEDIUM

### AP-11 — Queries N+1
- **Sinais:** query dentro de `for`/`forEach`/`map` (ex.: `for pedido in pedidos: cursor.execute("... WHERE pedido_id = ...")`; `User.query.get(t.user_id)` dentro de loop de tasks; `len(u.tasks)` lazy em loop; `db.get` aninhado em `enrollments.forEach`); várias `COUNT(*)` separadas que poderiam ser uma agregação.
- **Impacto:** 1 + N (ou 1 + N×M) round-trips; latência cresce com os dados.
- **Playbook:** P7.

### AP-12 — Código duplicado
- **Sinais:** mesmo bloco ≥ 5 linhas em ≥ 2 lugares: mapeamento row→dict repetido, cálculo de `overdue` copiado em 4 rotas, validações de criar/atualizar idênticas, regex de e-mail em dois arquivos, `to_dict` manual repetido, `process_task_data`/helpers existentes **não usados** enquanto as rotas reimplementam a lógica.
- **Impacto:** correção em um lugar deixa bugs nos outros.
- **Playbook:** P9, P11.

### AP-13 — Validação de entrada ausente ou inconsistente
- **Sinais:** `request.get_json()` / `req.body` acessado sem checar `None`; campos usados sem validar tipo (`preco < 0` com string → 500); `int(request.args[...])` sem try; validação em criar mas não em atualizar; sem limite de tamanho; e-mail sem validação; `PUT` aceita corpo vazio; ids de FK não verificados.
- **Impacto:** erros 500 por entrada do cliente, dados inconsistentes.
- **Playbook:** P9.

### AP-14 — Callback hell / fluxo assíncrono não gerenciado
- **Sinais:** ≥ 3 níveis de callbacks aninhados (`db.get(... db.get(... db.run(...`); contadores manuais de pendências (`coursesPending--`); sem `async/await`/Promises; resposta enviada de dentro de callback profundo; ausência de transação em fluxo multi-escrita (matrícula + pagamento + auditoria).
- **Impacto:** bugs de ordem/corrida, impossível raciocinar sobre erros.
- **Playbook:** P10.

### AP-15 — Integridade referencial e operações destrutivas incompletas
- **Sinais:** `DELETE` de entidade pai sem tratar filhos (mensagem do tipo "ficaram sujos no banco"); tabelas com `*_id INTEGER` sem `FOREIGN KEY`/`ON DELETE`; escrita multi-passo sem transação (estoque descontado depois de inserir pedido sem rollback); `PRAGMA foreign_keys` desligado.
- **Impacto:** dados órfãos, estado inconsistente.
- **Playbook:** P10, P5.

### AP-16 — APIs deprecated / obsoletas
Procure e recomende o equivalente moderno:

| Stack | Uso obsoleto (sinal) | Equivalente moderno |
|---|---|---|
| Python | `datetime.utcnow()` / `datetime.utcfromtimestamp()` (deprecated 3.12) | `datetime.now(timezone.utc)` |
| SQLAlchemy 1.x→2.x | `Model.query.get(id)` (legacy `Query.get`) | `db.session.get(Model, id)` |
| SQLAlchemy | `Model.query.all()/filter_by` em código novo; `db.engine.execute` | `db.session.execute(db.select(Model))` / `db.session.scalars(...)` |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder`, `app.json_encoder` | factory + `with app.app_context()`, `app.json.provider` |
| Flask | `app.run(debug=True)` embutido para produção | `flask run`/WSGI (gunicorn/waitress) + `FLASK_DEBUG` por env |
| Python | `hashlib.md5/sha1` para senha | `werkzeug.security.generate_password_hash` / `bcrypt` / `argon2` |
| Python | `from flask import json`; `pkg_resources`; `imp`; `distutils` (removidos 3.12) | `json`, `importlib.metadata`, `importlib` |
| Python | `%`-format / `+` para montar SQL | queries parametrizadas |
| Node.js | `new Buffer(x)` / `Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` |
| Node.js | pacote `request` (deprecated), `body-parser` separado no Express ≥ 4.16 | `fetch` nativo / `axios`; `express.json()` |
| Node.js | `crypto.createCipher`, `crypto.createHash('md5')` p/ senha | `crypto.scrypt` / `bcrypt` |
| Node.js | `var`, callbacks com `err` | `const/let`, `async/await` (`util.promisify`, `sqlite` promise wrapper) |
| Node.js | `res.send(status)` / `res.json(obj, status)` (Express 4 deprecated) | `res.status(s).json(obj)` |
| Node.js | `sqlite3 ...verbose()` em produção | remover; usar logging |
| Java | `new Date()/Calendar`, `Thread.stop` | `java.time` |
| PHP | `mysql_*` | PDO / `mysqli` com prepared statements |

- **Busca:** `grep -nE "utcnow|\.query\.get\(|before_first_request|json_encoder|new Buffer|Buffer\(|createCipher|body-parser|require\('request'\)"`.
- **Impacto:** warnings hoje, quebra em upgrades de runtime/biblioteca, riscos de segurança.
- **Playbook:** P12.

---

## LOW

### AP-17 — Magic numbers e magic strings
- **Sinais:** literais numéricos de regra de negócio sem nome (`> 10000`, `0.1`, `0.05`, `priority <= 2`, `range(10000)`, `substring(0, 10)`); listas de status/categorias/papéis repetidas inline (`['pending','in_progress','done','cancelled']` em vários arquivos); portas/URLs/hosts fixos.
- **Playbook:** P11.

### AP-18 — Nomenclatura ruim
- **Sinais:** variáveis de 1–2 letras fora de loops triviais (`u`, `e`, `p`, `cc`, `cid`, `usr`, `eml`, `pwd`, `p1..p5`); campos de payload crípticos que podem ganhar alias interno (`c_id` → `courseId`) mantendo o contrato externo; nomes genéricos (`data`, `result`, `Manager`, `helpers`); mistura de idiomas e de estilos (camelCase/snake_case).
- **Playbook:** P11.

### AP-19 — Código morto, imports não usados e variáveis sem uso
- **Sinais:** imports nunca referenciados (`import os, sys, json` / `import hashlib, json, re`); exports não usados (`totalRevenue`, `globalCache`); funções utilitárias nunca chamadas (`generate_id`, `sanitize_string`, `log_action`, `is_valid_color`, `process_task_data`); métodos de modelo não usados (`validate_status`, `is_admin`); variáveis atribuídas e não lidas (`p` em checkout lido mas hash nunca verificado).
- **Playbook:** P11.

### AP-20 — `print`/`console.log` como logging
- **Sinais:** `print(`/`console.log(` em controllers/models para eventos de negócio; logs com dados sensíveis (`console.log("Processando cartão ${cc} ...")` expõe número do cartão e chave); simulação de notificações por `print` ("ENVIANDO EMAIL").
- **Impacto:** sem níveis, sem redação de dados, polui stdout. Quando loga dado sensível (cartão/senha) eleve para **HIGH**.
- **Playbook:** P6, P11.

---

## Notas de detecção

- **Contagem mínima:** um projeto legado típico gera ≥ 10 findings. Se achar < 5, volte e releia cada arquivo à procura dos sinais acima.
- **Projetos já em camadas:** não presuma que estão corretos. Procure: lógica/queries nas rotas (AP-06), duplicação entre rotas e helpers (AP-12), config hardcoded em `app.py` (AP-01), segredos em services (AP-01/AP-08), hash fraco no model (AP-04), `to_dict` expondo senha (AP-04), N+1 em listagens (AP-11), APIs deprecated (AP-16), `except:` nus (AP-09), imports mortos (AP-19).
- **Uma ocorrência, um finding:** repetições do mesmo padrão no mesmo arquivo podem ser agrupadas (liste as linhas: `file:10-20, 44-52`).
