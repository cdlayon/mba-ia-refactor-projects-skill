# Audit Report — ecommerce-api-legacy

Data da execução: 2026-12-26 · Skill: `refactor-arch` (Fase 2)

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js)
Framework:     Express ^4.18.2
Dependencies:  sqlite3 ^5.1.6
Domain:        LMS API com fluxo de checkout (usuários, cursos, matrículas, pagamentos, auditoria) e relatório financeiro
Architecture:  Monolito em classe única — AppManager cria o banco, semeia dados, registra rotas e implementa checkout/relatório/exclusão; utils.js guarda config e estado global
Source files:  3 files analyzed (~140 LOC)
DB tables:     users, courses, enrollments, payments, audit_logs (SQLite em memória)
Entry point:   src/app.js (npm start, porta 3000)
Routes found:  3 endpoints
================================
```

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express
Files:   3 analyzed | ~140 lines of code

## Summary
CRITICAL: 3 | HIGH: 6 | MEDIUM: 4 | LOW: 3
Deprecated APIs: none detected

## Findings

### [CRITICAL] Hardcoded Credentials (AP-01)
File: utils.js:1-7
Description: O objeto `config` contém `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` e `smtpUser` em texto puro, além da porta fixa 3000.
Impact: Qualquer pessoa com acesso ao repositório obtém chave de pagamento "live" e credenciais; rotacionar exige novo deploy.
Recommendation: Mover para `src/config/index.js` lendo `process.env` (`PORT`, `PAYMENT_GATEWAY_KEY`, `DB_PATH`), criar `.env.example`; tratar as chaves já versionadas como vazadas (Playbook P1).

### [CRITICAL] God Class / God File (AP-03)
File: AppManager.js:1-141
Description: A classe `AppManager` cria a conexão SQLite (L7), define schema e seeds (L10-23), registra todas as rotas HTTP (L25-137), implementa o checkout inteiro (L28-78), monta o relatório financeiro (L80-129) e exclui usuários (L131-137).
Impact: Impossível testar qualquer parte isoladamente; toda mudança afeta todas as responsabilidades.
Recommendation: Separar em `config/`, `database/`, `models/`, `services/`, `controllers/`, `routes/`, `middlewares/` com composition root em `app.js` (Playbook P3).

### [CRITICAL] Tratamento inseguro de senhas (AP-04)
File: utils.js:17-23, AppManager.js:12, AppManager.js:18, AppManager.js:68
Description: `badCrypto` "criptografa" com um loop de 10.000 concatenações de base64 e trunca em 10 caracteres (hash trivialmente colidível e reversível); o seed grava a senha `'123'` em texto puro; usuários novos sem senha recebem a senha padrão `"123456"`.
Impact: Contas comprometidas por qualquer vazamento do banco; senha padrão previsível.
Recommendation: `crypto.scrypt` com salt aleatório, `timingSafeEqual` na verificação, seed com hash e exigir senha no cadastro implícito (Playbook P8).

### [HIGH] Lógica de negócio presa na rota (AP-06)
File: AppManager.js:28-78, AppManager.js:80-129, AppManager.js:131-137
Description: Os handlers das rotas fazem validação, busca de curso/usuário, criação de usuário, cobrança fake (`cc.startsWith("4")`), matrícula, pagamento, auditoria e cache, e a montagem do relatório financeiro.
Impact: Regras de checkout e de relatório não são reutilizáveis nem testáveis sem subir o Express.
Recommendation: `CheckoutService`, `ReportService`, controllers finos e gateway de pagamento isolado (Playbook P4).

### [HIGH] Estado global mutável (AP-07)
File: utils.js:9-15, utils.js:25
Description: `globalCache` e `totalRevenue` são variáveis de módulo mutáveis exportadas; `logAndCache` escreve no cache global sem limite.
Impact: Estado compartilhado entre requisições, vazamento de memória, impossível isolar testes.
Recommendation: Cache como serviço instanciado e injetado (ou removido se sem leitores); eliminar `totalRevenue` (Playbook P5).

### [HIGH] Acoplamento forte / sem injeção de dependência (AP-08)
File: AppManager.js:7, AppManager.js:25-26, AppManager.js:2, app.js:8-10
Description: O banco é instanciado dentro do construtor; as rotas são registradas por um método da classe de domínio; a classe importa diretamente config e helpers globais; `app.js` chama `initDb` e `setupRoutes` na ordem.
Impact: Não é possível trocar banco/gateway nem testar com doubles.
Recommendation: Composition root em `app.js` que cria conexão, models, services e controllers e os injeta por construtor (Playbook P5).

### [HIGH] Ausência de tratamento de erros centralizado (AP-09)
File: AppManager.js:38, AppManager.js:41, AppManager.js:48, AppManager.js:51, AppManager.js:55, AppManager.js:57-61, AppManager.js:69-70, AppManager.js:92-93, AppManager.js:104-106, AppManager.js:133-135
Description: Erros respondem com strings soltas ("Erro DB", "Erro Matrícula", "Erro Pagamento"); o callback da auditoria (L57) ignora `err`; as queries do relatório (L92, L104, L106) não checam `err`, então `enrollments.length` lança `TypeError` e derruba o processo; o `DELETE` responde sucesso mesmo com erro (L133-135).
Impact: Erros engolidos, formato inconsistente e crash em falha de banco.
Recommendation: Classes de erro HTTP + middleware `errorHandler` + wrapper async nas rotas (Playbook P6).

### [HIGH] Autenticação e autorização ausentes (AP-10)
File: AppManager.js:80, AppManager.js:131, AppManager.js:40-75
Description: `/api/admin/financial-report` e `DELETE /api/users/:id` são públicos; o checkout para e-mail já cadastrado ignora a senha (`pwd` nunca é verificada), permitindo matricular e cobrar em nome de outro usuário.
Impact: Qualquer cliente lê dados financeiros, apaga usuários e age em nome de terceiros.
Recommendation: Exigir token administrativo (`X-Admin-Token`, vindo da config) nas rotas `/api/admin/*` e `DELETE /api/users/:id`; verificar senha de usuário existente no checkout (Playbook P13).

### [HIGH] Dados sensíveis em logs (AP-20)
File: AppManager.js:45, utils.js:13
Description: `console.log("Processando cartão ${cc} na chave ${config.paymentGatewayKey}")` imprime o número completo do cartão e a chave do gateway; `logAndCache` loga cada chave de cache.
Impact: Violação de PCI-DSS e vazamento de segredos em logs.
Recommendation: Logger com redação (apenas últimos 4 dígitos), nunca logar a chave do gateway (Playbook P6, P11).

### [MEDIUM] Queries N+1 (AP-11)
File: AppManager.js:89-127
Description: O relatório executa 1 query de cursos + 1 de matrículas por curso + 2 queries (usuário e pagamento) por matrícula.
Impact: Número de queries cresce com cursos × matrículas.
Recommendation: Uma query com `JOIN` de courses/enrollments/users/payments agrupada em memória (Playbook P7).

### [MEDIUM] Callback hell e fluxo assíncrono não gerenciado (AP-14)
File: AppManager.js:37-77, AppManager.js:83-128
Description: Até 6 níveis de callbacks aninhados no checkout e contadores manuais (`coursesPending`, `enrPending`) para saber quando responder no relatório; mistura de `self`, `this` e arrow functions.
Impact: Difícil raciocinar sobre ordem e erros; risco de resposta duplicada ou nunca enviada.
Recommendation: Wrappers promisificados do SQLite e `async/await` (Playbook P10).

### [MEDIUM] Integridade referencial e operações sem transação (AP-15)
File: AppManager.js:12-16, AppManager.js:50-57, AppManager.js:69, AppManager.js:131-137
Description: Tabelas sem `FOREIGN KEY`; matrícula + pagamento + auditoria são gravados em passos independentes sem transação; o usuário é criado antes da cobrança (cobrança recusada deixa usuário órfão); o `DELETE` apaga só `users` e a própria resposta admite que matrículas e pagamentos "ficaram sujos no banco".
Impact: Dados órfãos (o relatório mostra aluno "Unknown") e estados parciais.
Recommendation: Transação no checkout (cobrar → criar usuário → matricular → pagar → auditar) e exclusão em cascata de payments → enrollments → user (Playbook P10).

### [MEDIUM] Validação de entrada ausente ou inconsistente (AP-13)
File: AppManager.js:29-35, AppManager.js:46, AppManager.js:132
Description: Só verifica presença de `usr`, `eml`, `c_id`, `card`; sem formato de e-mail, tipo de `c_id` ou tamanho do cartão; `req.params.id` usado sem validar.
Impact: Dados inválidos chegam ao banco; comportamento imprevisível.
Recommendation: Validador de payload no controller, retornando 400 com mensagem única (Playbook P9).

### [LOW] Magic numbers e strings (AP-17)
File: utils.js:19, utils.js:22, utils.js:6, AppManager.js:46, AppManager.js:68
Description: `10000` iterações, `substring(0, 10)`, porta `3000`, prefixo de cartão `"4"`, senha `"123456"` e status `'PAID'`/`'DENIED'` soltos no código.
Impact: Regras implícitas e difíceis de alterar.
Recommendation: Constantes nomeadas em `config/` (Playbook P11).

### [LOW] Nomenclatura ruim (AP-18)
File: AppManager.js:29-33, AppManager.js:43, AppManager.js:52, AppManager.js:4
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`, `enrId` e a classe genérica `AppManager`; payload com chaves crípticas (`usr`, `eml`, `pwd`, `c_id`).
Impact: Legibilidade reduzida (as chaves do payload são contrato e permanecem, com alias interno).
Recommendation: Nomes descritivos (`name`, `email`, `password`, `courseId`, `card`) mapeando o contrato no controller (Playbook P11).

### [LOW] Código morto e exports sem uso (AP-19)
File: AppManager.js:2, utils.js:5, utils.js:10, utils.js:25, AppManager.js:26
Description: `badCrypto`/`logAndCache`/`totalRevenue` importados mas `totalRevenue` nunca usado; `globalCache` exportado e nunca lido; `smtpUser`, `dbUser` e `dbPass` sem uso; `const self = this` redundante.
Impact: Ruído e falsa sensação de funcionalidade.
Recommendation: Remover (Playbook P11).

================================
Total: 16 findings
================================
