# Desafio: Skill `refactor-arch` — Refatoração Arquitetural Automatizada

MBA de IA · Módulo Desenvolvimento de Software e Aplicações com IA.

Este repositório contém a skill `refactor-arch` (análise → auditoria → refatoração para MVC), o resultado da sua execução em 3 projetos legados (2 Python/Flask e 1 Node.js/Express), os relatórios de auditoria e esta documentação. O enunciado original do desafio está em https://github.com/devfullcycle/mba-ia-refactor-projects-skill.

## Como este trabalho foi produzido (leia primeiro)

- **Ferramenta:** a skill foi escrita no formato Claude Code (`.claude/skills/refactor-arch/SKILL.md` + `references/`), mas o trabalho foi executado no **Kiro IDE** por um assistente de IA, sem acesso ao Claude Code. As três fases foram executadas por esse assistente seguindo o procedimento do `SKILL.md` e dos arquivos de referência. A invocação `claude "/refactor-arch"` **não foi testada**. Recomendo rodá-la nos 3 projetos (seção 4) e comparar os relatórios gerados com os de `reports/`.
- **Pausa da Fase 2:** a skill exige confirmação antes de alterar arquivos. Nesta execução, a confirmação foi dada de antemão pelo pedido de resolver o desafio completo.
- **Validação:** feita de verdade. Cada projeto foi iniciado e exercitado por um smoke test HTTP (`scripts/smoke_project*.py`), antes e depois da refatoração. Os logs estão em `reports/logs/`. Não há screenshots; os logs fazem esse papel.
- **Git:** o repositório base foi baixado como zip e inicializado localmente (`git init`). Os commits existem localmente, mas **não houve fork nem push para o GitHub** (sem credenciais). Para entregar, crie o fork, adicione-o como `remote` e faça o push (seção 4). O autor dos commits é um placeholder (`Aluno MBA`).

---

## A) Análise Manual

Análise feita lendo o código antes de criar a skill. Linhas referem-se aos arquivos **originais** (commit `baseline`).

### Projeto 1 — `code-smells-project` (Python/Flask, E-commerce)

| # | Sev. | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection: todas as queries concatenam strings | `models.py:28, 48-50, 110, 291-297` (e outras) | Bypass de login comprovado (`' OR '1'='1' --` autentica como admin). Leitura/destruição arbitrária de dados |
| 2 | CRITICAL | `SECRET_KEY` hardcoded e devolvida em `/health` | `app.py:7`, `controllers.py:289` | Segredo vaza no repositório e por HTTP |
| 3 | CRITICAL | Endpoints `/admin/query` (SQL arbitrário) e `/admin/reset-db` sem autenticação; `debug=True` em `0.0.0.0` | `app.py:47-78, 88` | Execução remota/destruição de dados por qualquer cliente |
| 4 | CRITICAL | Senhas em texto puro e devolvidas na API | `models.py:79-86, 105-131`, `database.py:75-83` | Vazamento total de credenciais |
| 5 | CRITICAL | God file: `models.py` mistura 3 domínios, regras, SQL e relatório | `models.py:1-314` | Impossível testar isoladamente; toda mudança afeta tudo |
| 6 | HIGH | Conexão global mutável compartilhada (`global db_connection`, `check_same_thread=False`) | `database.py:4-11` | Condições de corrida e testes acoplados |
| 7 | MEDIUM | N+1 em pedidos (query de itens por pedido e de produto por item) | `models.py:171-233` | Latência linear no volume |
| 8 | MEDIUM | `try/except Exception: return str(e)` repetido em 17 handlers | `controllers.py` inteiro | Vaza detalhes internos; duplicação |
| 9 | LOW | Magic numbers (faixas de desconto `10000/0.1`…, listas de categoria/status) | `models.py:256-262`, `controllers.py:52, 242` | Regra de negócio escondida em literais |
| 10 | LOW | `print` como log, notificações simuladas por `print`, `cursor2/cursor3`, `id` sombreando built-in | `controllers.py:8-250`, `models.py:187-223` | Legibilidade e sem controle de log |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

| # | Sev. | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | God class `AppManager`: banco, schema/seed, rotas, checkout, relatório e delete | `AppManager.js:1-141` | Nenhuma responsabilidade testável sozinha |
| 2 | CRITICAL | Credenciais e chave de gateway `pk_live_...` hardcoded | `utils.js:1-7` | Segredos de produção versionados |
| 3 | CRITICAL | "Criptografia" caseira (`badCrypto`), senha padrão `123456`, seed com senha em texto puro | `utils.js:17-23`, `AppManager.js:12, 18, 68` | Hash trivialmente colidível; senha previsível |
| 4 | HIGH | Número do cartão e chave do gateway impressos em log | `AppManager.js:45` | Violação PCI-DSS; vazamento de segredos em logs |
| 5 | HIGH | Rotas financeira/de exclusão públicas; checkout não valida a senha de usuário existente | `AppManager.js:40-75, 80, 131` | Qualquer um lê finanças, apaga usuários e age em nome de outro |
| 6 | MEDIUM | N+1 no relatório (cursos → matrículas → usuário/pagamento) com contadores manuais | `AppManager.js:80-129` | Queries crescem com cursos × matrículas |
| 7 | MEDIUM | Callback hell, erros ignorados (`err` não checado) derrubam o processo | `AppManager.js:37-77, 92-106` | Crash em falha de banco; fluxo ilegível |
| 8 | MEDIUM | `DELETE` deixa matrículas e pagamentos órfãos; escrita multi-passo sem transação | `AppManager.js:50-57, 131-137` | Relatório mostra "Unknown"; estados parciais |
| 9 | LOW | Variáveis `u, e, p, cid, cc`, magic numbers (`10000`, `substring(0,10)`, `"4"`) | `AppManager.js:29-33, 46`, `utils.js:19-22` | Legibilidade |
| 10 | LOW | Estado global exportado sem uso (`globalCache`, `totalRevenue`), config morta (`dbUser`, `smtpUser`) | `utils.js:5, 9-10, 25` | Ruído e falsa sensação de funcionalidade |

### Projeto 3 — `task-manager-api` (Python/Flask, camadas parciais)

| # | Sev. | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | `SECRET_KEY` e senha SMTP hardcoded | `app.py:13`, `services/notification_service.py:9-10` | Credenciais versionadas |
| 2 | CRITICAL | Senhas com MD5 sem salt, e `to_dict()` devolve o hash em `/users/<id>`, criação, update e login | `models/user.py:21, 29, 32`, `routes/user_routes.py:33, 85, 129, 209` | Hash quebrado em segundos entregue ao cliente |
| 3 | CRITICAL | `debug=True` em `0.0.0.0` | `app.py:34` | Console Werkzeug = execução remota de código |
| 4 | HIGH | Rotas fazem validação, regra, serialização e queries (a camada `services/` não é usada) | `routes/task_routes.py:11-299`, `routes/report_routes.py:12-155` | Regras não reutilizáveis nem testáveis sem HTTP |
| 5 | HIGH | Login devolve `fake-jwt-token-<id>`; `POST /users` aceita `role: admin` do cliente; `DELETE /users` sem autorização | `routes/user_routes.py:52, 134-151, 210` | Escalonamento de privilégio trivial |
| 6 | MEDIUM | N+1: `User.get`/`Category.get` por task; `len(u.tasks)` por usuário; contagens por categoria | `task_routes.py:41-57`, `user_routes.py:22`, `report_routes.py:55-56, 161-163` | Queries crescem com o volume |
| 7 | MEDIUM | Regra "task atrasada" copiada em 6 lugares enquanto `Task.is_overdue()` existe sem uso; `process_task_data` nunca chamado | `task_routes.py:30-39, 71-80`, `models/task.py:50-60`, `utils/helpers.py:57-108` | Correções divergem |
| 8 | MEDIUM | `priority: "alta"` causa `TypeError` → HTTP 500 (reproduzido); `except:` nus em 12 pontos | `task_routes.py:113`, vários | Entrada do cliente vira erro 500; falhas engolidas |
| 9 | LOW | Imports sem uso, `helpers.py` quase todo morto, `NotificationService` nunca chamado | `app.py:7`, `utils/helpers.py`, `task_routes.py:7` | Ruído; falsa impressão de funcionalidades |
| 10 | LOW | Magic numbers (`1..5`, `3/200`, `4`), variáveis `p1..p5`, `t`, `u`; `datetime.utcnow()` deprecated | `report_routes.py:24-28`, `task_routes.py:96-113` | Legibilidade e `DeprecationWarning` no Python 3.12 |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                              # o "prompt": 3 fases + regras gerais
└── references/
    ├── project-analysis.md               # Fase 1: heurísticas de stack, banco, domínio, arquitetura
    ├── anti-patterns-catalog.md          # Fase 2: 20 anti-patterns + tabela de APIs deprecated
    ├── audit-report-template.md          # Fase 2: formato do relatório
    ├── mvc-architecture-guidelines.md    # Fase 3: camadas MVC, estruturas por stack
    └── refactoring-playbook.md           # Fase 3: 13 padrões antes/depois
```

A skill está copiada, idêntica, nos 3 projetos.

### Decisões de design

- **SKILL.md é o procedimento; `references/` é o conhecimento.** O SKILL.md só diz o que fazer em cada fase e qual arquivo ler *naquele momento* (carregamento sob demanda mantém o contexto enxuto). Nada nele cita linguagem ou framework.
- **Contrato de saída fixo.** Os blocos impressos (`PHASE 1`, `ARCHITECTURE AUDIT REPORT`, `PHASE 3`) têm formato definido, o que torna os relatórios comparáveis entre projetos e verificáveis.
- **Pausa obrigatória.** A Fase 2 termina com `Proceed with refactoring (Phase 3)? [y/n]` e a regra "nenhum arquivo é alterado antes da confirmação" (único arquivo permitido: o relatório).
- **Evidência acima de impressão.** Todo finding exige `arquivo:linhas` verificadas. Durante este trabalho, esta regra pegou um erro meu: eu havia escrito que a exclusão de categoria deixava `category_id` órfão no projeto 3. Um teste rápido mostrou que o ORM já zera o campo. Corrigi o relatório e acrescentei ao SKILL.md a regra de verificar comportamento implícito antes de reportar.
- **Contrato externo preservado.** A Fase 3 começa guardando o mapa de rotas da Fase 1 e valida cada uma ao final. Mudanças inevitáveis de segurança vão para uma seção explícita `Breaking / Security Changes`.
- **Validação obrigatória.** A Fase 3 só pode imprimir ✓ depois de iniciar a aplicação e chamar cada endpoint.

### Catálogo de anti-patterns (20 entradas)

| Severidade | Anti-patterns | Motivo da inclusão |
|---|---|---|
| CRITICAL | AP-01 credenciais hardcoded · AP-02 SQL injection · AP-03 God class/file · AP-04 senhas inseguras · AP-05 endpoints perigosos/debug | Aparecem nos 3 projetos e têm exploração direta |
| HIGH | AP-06 lógica de negócio no controller · AP-07 estado global mutável · AP-08 acoplamento sem DI · AP-09 erros sem tratamento central · AP-10 autenticação ausente/falsa | Violações de MVC/SOLID que impedem teste e manutenção |
| MEDIUM | AP-11 N+1 · AP-12 duplicação · AP-13 validação ausente · AP-14 callback hell · AP-15 integridade referencial/transação · **AP-16 APIs deprecated** | Performance moderada e padronização |
| LOW | AP-17 magic numbers · AP-18 nomes ruins · AP-19 código morto · AP-20 `print` como log (sobe a HIGH se logar dado sensível) | Legibilidade |

Cada entrada traz **sinais acionáveis** (ex.: "query dentro de `for`", regex de busca por stack), impacto e o padrão do playbook que a corrige. **APIs deprecated** (AP-16) tem tabela própria por ecossistema (`datetime.utcnow`, `Query.get`, `new Buffer`, `hashlib.md5` para senha, `res.send(status)`…) com o equivalente moderno. No projeto 3 ela encontrou `Query.get()` e `datetime.utcnow()`, e o `seed.py` emitia `DeprecationWarning` de verdade no Python 3.12.

### Playbook (13 padrões, todos com antes/depois)

P1 config/segredos · P2 queries parametrizadas · P3 quebrar God class em MVC · P4 controller fino · P5 sem estado global + composition root/DI · P6 erros centralizados + logging · P7 eliminar N+1 · P8 hash de senha (inclui migração transparente de hash legado) · P9 validação e deduplicação · P10 async/await, transações e cascata · P11 constantes, nomes e código morto · P12 APIs deprecated · P13 endpoints perigosos e autenticação.

### Como garanti que é agnóstica de tecnologia

1. O SKILL.md descreve **conceitos** (camada de dados, rota, controller, composition root), nunca arquivos de uma stack.
2. A detecção de stack (`project-analysis.md`) usa tabelas de manifestos/imports para ~10 linguagens e ~10 frameworks, não código.
3. Os sinais do catálogo trazem variações por stack (`execute("..."+x)`, `` db.run(`...${x}`) ``, `.format()`, `text(f"...")`).
4. O playbook mostra a mesma transformação em Python e Node.js; as guidelines trazem mapeamento para Django, Spring, Laravel e Go.
5. As guidelines têm uma tabela de **adaptação por nível de organização** (arquivo único, 2 arquivos, camadas parciais). No projeto 3 isso evitou recriar do zero: `routes/` virou só roteamento e ganhou `controllers/`, e `services/` passou a conter regra de negócio.
6. Testada nos 3 projetos: Flask sem camadas, Express com God class e Flask com camadas parciais.

### Desafios e como resolvi

| Desafio | Solução |
|---|---|
| Ambiente sem Python, Node nem Git | Usei distribuições portáteis em `%TEMP%` (fora do repositório) |
| Preservar o contrato sem manter falhas de segurança | Seção `Breaking / Security Changes` obrigatória e separada |
| Dado legado após trocar o hash de senha | P8 inclui migração transparente: hash MD5 antigo é aceito uma vez e regravado como hash seguro |
| Projeto 3 já tem camadas | Regra de adaptação: reaproveitar e mover, não recriar |
| Relatório com linhas exatas | Regra de confirmar com busca numerada; usei `Select-String` para fechar cada linha |
| Node com `sqlite3` e transações em uma conexão | Wrapper promisificado com lock de transações |

---

## C) Resultados

### Resumo dos relatórios de auditoria

| Projeto | Stack | Arquivos | LOC | CRITICAL | HIGH | MEDIUM | LOW | Total | Deprecated |
|---|---|---|---|---|---|---|---|---|---|
| 1 `code-smells-project` | Python + Flask 3.1.1 | 4 | ~664 | 5 | 5 | 4 | 4 | **18** | nenhuma |
| 2 `ecommerce-api-legacy` | Node.js + Express 4 | 3 | ~140 | 3 | 6 | 4 | 3 | **16** | nenhuma |
| 3 `task-manager-api` | Python + Flask 3.0 + SQLAlchemy | 12 | ~969 | 3 | 4 | 6 | 4 | **17** | 2 (`Query.get`, `utcnow`) |

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md). Todos os critérios de aceite foram atingidos nos 3 projetos: stack detectada, ≥ 5 findings, ≥ 1 CRITICAL/HIGH e aplicação funcionando.

### Antes / depois

**Projeto 1:** 4 arquivos, sem camadas → 20+ módulos.
```
ANTES                         DEPOIS
app.py  (rotas+SQL+admin)     app.py (entry point)
controllers.py (292 linhas)   src/app.py (composition root)
models.py (314 linhas)        src/config/settings.py
database.py (conexão global)  src/database/connection.py
                              src/models/{produto,usuario,pedido,admin}_model.py
                              src/validators/validators.py
                              src/services/{pedido,notificacao}_service.py
                              src/controllers/{produto,usuario,pedido,sistema}_controller.py
                              src/views/routes.py
                              src/middlewares/{error_handler,auth}.py
```

**Projeto 2:** `AppManager.js` (141 linhas) + `utils.js` → módulos por camada.
```
ANTES                         DEPOIS
src/app.js                    src/app.js (composition root, createApp)
src/AppManager.js (God)       src/config/index.js
src/utils.js (config+global)  src/database/{connection,schema}.js
                              src/models/index.js
                              src/services/{checkout,report,password,paymentGateway,cache}*.js
                              src/controllers/{checkout,admin}Controller.js
                              src/routes/index.js
                              src/middlewares/{errorHandler,errors,adminAuth}.js
```

**Projeto 3:** camadas já existiam, mas as rotas faziam tudo.
```
ANTES                         DEPOIS
app.py (config hardcoded)     app.py (create_app) + config.py
routes/* (regra+queries)      routes/* (só Blueprints)
services/ (1 classe sem uso)  controllers/{task,user,report,category}_controller.py   (novo)
utils/helpers.py (morto)      services/{task,user,report,category}_service.py + notification_service.py
models/ (só dados)            middlewares/{error_handler,auth}.py                     (novo)
                              utils/{clock,validators}.py ; models/ com is_overdue, hash seguro
```

### Validação (smoke tests HTTP, antes → depois)

| Projeto | Antes (código original) | Depois (refatorado) | Log |
|---|---|---|---|
| 1 | 26/27 (falha esperada: SQL injection no login funcionava) | **32/32** | `reports/logs/baseline-project-1.txt` → `after-project-1.txt` |
| 2 | 9/9 (relatório mostrava aluno `Unknown` após `DELETE`) | **16/16** | `baseline-project-2.txt` → `after-project-2.txt` |
| 3 | 42/45 (falhas esperadas: `priority:"alta"` dava 500; hash de senha exposto em 2 respostas) | **50/50** | `baseline-project-3.txt` → `after-project-3.txt` |

Teste adicional no projeto 3: com `warnings.simplefilter("error")`, o login com um hash MD5 legado funciona, migra o hash para scrypt e as principais rotas respondem sem nenhum `DeprecationWarning`.

### Cobertura da análise manual pela Fase 2

Todos os 30 problemas da seção A (10 por projeto) foram encontrados pela auditoria da skill (mínimo exigido: 5 por projeto). Mapeamento do projeto 1: SQL injection → AP-02, `SECRET_KEY` → AP-01, admin/debug → AP-05, senhas → AP-04, God file → AP-03, conexão global → AP-07, N+1 → AP-11, `try/except` repetido → AP-09, magic numbers → AP-17, `print`/nomes → AP-20/AP-18. Os projetos 2 e 3 seguem o mesmo padrão e cobrem também AP-06, AP-10, AP-12, AP-13, AP-14, AP-15, AP-16 e AP-19.

### Logs das aplicações rodando após a refatoração

Trechos condensados (campos longos abreviados com `...`) de `reports/logs/after-project-*.txt`. Cada linha corresponde a uma requisição real ao servidor refatorado; os arquivos completos têm todas as requisições, e os `baseline-*` mostram o código original).

**Projeto 1** (Flask, porta 5000) — `after-project-1.txt`
```
[OK  ] GET    /health               -> 200 health | {"counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status":"ok",...}
[OK  ] POST   /login                -> 401 SQLi no login bloqueado | {"erro":"Email ou senha inválidos","sucesso":false}
[OK  ] POST   /pedidos              -> 201 criar pedido | {"dados":{"pedido_id":1,"total":6179.79},"mensagem":"Pedido criado com sucesso",...}
[OK  ] POST   /admin/query          -> 404 /admin/query removido
[OK  ] POST   /admin/reset-db       -> 403 reset-db sem token negado | {"erro":"Acesso negado"}
RESULTADO: 32/32 verificações passaram
```
(Antes, em `baseline-project-1.txt`: `POST /login -> 200` com a injeção, e `RESULTADO: 26/27`.)

**Projeto 2** (Express, porta 3000) — `after-project-2.txt`
```
[OK  ] POST   /api/checkout                 -> 200 checkout sucesso (novo usuario) | {"msg":"Sucesso","enrollment_id":2}
[OK  ] POST   /api/checkout                 -> 401 usuario existente com senha errada | Credenciais inválidas
[OK  ] GET    /api/admin/financial-report   -> 403 relatorio sem token negado | Acesso negado
[OK  ] DELETE /api/users/1                  -> 200 | Usuário deletado com sucesso (matrículas e pagamentos removidos).
[OK  ] sem matriculas orfas ('Unknown') apos deletar usuario
RESULTADO: 16/16 verificações passaram
```

**Projeto 3** (Flask + SQLAlchemy, porta 5000) — `after-project-3.txt`
```
[OK  ] GET    /tasks                -> 200 | [{"category_name":"Backend",...,"overdue":true,...}]
[OK  ] POST   /tasks                -> 400 criar task prioridade tipo errado | {"error":"Prioridade inválida"}   (antes: HTTP 500)
[OK  ] usuario por id nao expoe password                                                                  (antes: FAIL)
[OK  ] DELETE /users/4              -> 401 deletar usuario sem token negado
[OK  ] GET    /reports/summary      -> 200 | {"overdue":{"count":2,...},"overview":{...}}
RESULTADO: 50/50 verificações passaram
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** Linguagem detectada | ✓ Python | ✓ JavaScript | ✓ Python |
| Framework detectado | ✓ Flask 3.1.1 | ✓ Express ^4.18.2 | ✓ Flask 3.0.0 + SQLAlchemy |
| Domínio descrito | ✓ E-commerce | ✓ LMS + checkout | ✓ Task Manager |
| Nº de arquivos condiz | ✓ 4 | ✓ 3 | ✓ 12 |
| **Fase 2** Relatório segue o template | ✓ | ✓ | ✓ |
| Arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Ordenado CRITICAL → LOW | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ 18 | ✓ 16 | ✓ 17 |
| APIs deprecated incluídas | ✓ (nenhuma) | ✓ (nenhuma) | ✓ (2) |
| Pausa para confirmação | ✓ (ver ressalva) | ✓ | ✓ |
| **Fase 3** Estrutura MVC | ✓ | ✓ | ✓ |
| Config extraída, sem hardcoded | ✓ | ✓ | ✓ |
| Models abstraem os dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ | ✓ | ✓ |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Erros centralizados | ✓ | ✓ | ✓ |
| Entry point claro | ✓ | ✓ | ✓ |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem | ✓ (com mudanças listadas) | ✓ (idem) | ✓ (idem) |

Ressalva sobre a pausa: a confirmação foi dada de antemão (ver o início deste README).

### Mudanças de contrato por segurança (registradas em cada README de projeto)

- **P1:** `/admin/query` removido; `/admin/reset-db` exige `X-Admin-Token`; API não devolve mais `senha` nem `secret_key`.
- **P2:** rotas `/api/admin/*` e `DELETE /api/users/:id` exigem `X-Admin-Token`; checkout de usuário existente exige a senha correta; `DELETE` apaga em cascata.
- **P3:** token assinado no lugar do fake; `DELETE /users` e atribuição de `role` exigem admin; hash de senha não é mais devolvido; senha mínima 6.

### Observações por stack

- **Python/Flask sem camadas (P1):** o catálogo achou os problemas de maior impacto (injection, segredos, endpoints admin). A Fase 3 criou todas as camadas e uma conexão por requisição.
- **Node/Express (P2):** o mesmo catálogo funcionou com os sinais de JS (template literals, callbacks). O problema distintivo foi o callback hell, resolvido com wrapper promisificado e transação.
- **Flask com camadas (P3):** é onde a regra de adaptação mais importou. Em vez de recriar a estrutura, a skill moveu a lógica das rotas para controllers e services, e achou problemas que só aparecem em projetos "organizados" (duplicação de regra com helper existente sem uso, `Query.get` deprecated, `to_dict` vazando hash).
- **SQL injection no projeto 2:** o catálogo não reportou, porque o código original usa `?` corretamente. A skill não deve inventar findings.

---

## D) Como Executar

### Pré-requisitos

- **Claude Code** instalado e autenticado (ou outra ferramenta com suporte a skills; adapte o caminho `.claude/skills/`). Confirme os comandos na [documentação oficial](https://docs.claude.com/en/docs/claude-code/skills), que muda com frequência:
  ```bash
  npm install -g @anthropic-ai/claude-code   # instalação (requer Node.js 18+)
  claude                                      # primeira execução: faz o login/autenticação
  ```
  A skill é descoberta automaticamente quando você abre o Claude Code dentro de um projeto que contém `.claude/skills/refactor-arch/SKILL.md`; digite `/refactor-arch` para invocá-la.
- Python 3.10+ (projetos 1 e 3) e Node.js 18+ com npm (projeto 2).
- Git.

### Rodar a skill em cada projeto

```bash
# Projeto 1 (a skill já está em .claude/skills/refactor-arch/)
cd code-smells-project
claude "/refactor-arch"
# revise o relatório da Fase 2 e responda "y" para refatorar

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Para voltar ao código legado e reexecutar a skill: `git checkout <commit-baseline> -- <projeto>` (o primeiro commit do histórico é o baseline).

### Validar a refatoração

Os scripts abaixo sobem o servidor, rodam as verificações HTTP e derrubam o processo (PowerShell; em Linux/macOS, inicie o servidor em outro terminal e rode `python scripts/smoke_projectN.py <url>`).

```powershell
# Projeto 1 (porta 5000)
cd code-smells-project; pip install -r requirements.txt; cd ..
./scripts/with_server.ps1 -Project code-smells-project -Server "python app.py" -Smoke smoke_project1.py -Port 5000 -Env @{ADMIN_TOKEN='test-token'}

# Projeto 2 (porta 3000)
cd ecommerce-api-legacy; npm install; cd ..
./scripts/with_server.ps1 -Project ecommerce-api-legacy -Server "npm.cmd start" -Smoke smoke_project2.py -Port 3000 -Env @{ADMIN_TOKEN='test-token'}

# Projeto 3 (porta 5000; pare o servidor do projeto 1 antes)
cd task-manager-api; pip install -r requirements.txt; python seed.py; cd ..
./scripts/with_server.ps1 -Project task-manager-api -Server "python app.py" -Smoke smoke_project3.py -Port 5000
```

Resultado esperado: `RESULTADO: N/N verificações passaram` (32/32, 16/16 e 50/50).

### Publicar no GitHub

```bash
git remote add origin https://github.com/<seu-usuario>/mba-ia-refactor-projects-skill.git
git push -u origin main
```

### Estrutura do repositório

```
.
├── README.md
├── code-smells-project/   # P1 refatorado + .claude/skills/refactor-arch/
├── ecommerce-api-legacy/  # P2 refatorado + .claude/skills/refactor-arch/
├── task-manager-api/      # P3 refatorado + .claude/skills/refactor-arch/
├── reports/               # audit-project-{1,2,3}.md e logs/ (antes/depois)
└── scripts/               # smoke tests e with_server.ps1
```
