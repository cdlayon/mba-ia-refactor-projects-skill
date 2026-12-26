# Análise de Projeto — Heurísticas (Fase 1)

Objetivo: descobrir **o que o projeto é** sem assumir a stack. Use os sinais abaixo em ordem; o primeiro que confirmar vence, os demais refinam.

## 1. Arquivos ignorados na contagem

`.git/`, `node_modules/`, `venv/`, `.venv/`, `__pycache__/`, `dist/`, `build/`, `target/`, `vendor/`, `.claude/`, `*.db`, `*.sqlite`, lockfiles (`package-lock.json`, `yarn.lock`, `poetry.lock`), binários, imagens.
"Source files" = arquivos de código-fonte da aplicação (+ scripts como `seed.py`). Contagem de LOC: linhas não vazias.

## 2. Linguagem

| Sinal (manifesto / extensão) | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `*.py` | Python |
| `package.json`, `*.js`, `*.mjs`, `*.cjs` | JavaScript (Node.js) |
| `tsconfig.json`, `*.ts` | TypeScript |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `*.csproj`, `*.cs` | C# |
| `go.mod`, `*.go` | Go |
| `composer.json`, `*.php` | PHP |
| `Gemfile`, `*.rb` | Ruby |

Se houver mais de uma, a linguagem da **aplicação** é a que contém o ponto de entrada e as rotas.

## 3. Framework e versão

Leia o manifesto de dependências e confirme com imports/uso no código.

| Import / dependência | Framework | Marcadores de rota |
|---|---|---|
| `flask` | Flask | `@app.route`, `@bp.route`, `Blueprint`, `app.add_url_rule` |
| `fastapi` | FastAPI | `@app.get/post`, `APIRouter` |
| `django` | Django | `urls.py`, `urlpatterns`, `views.py` |
| `express` | Express | `app.get/post/put/delete`, `express.Router()` |
| `@nestjs/core` | NestJS | `@Controller`, `@Get` |
| `koa`, `fastify`, `hapi` | idem | `router.get`, `fastify.get` |
| `spring-boot` | Spring | `@RestController`, `@GetMapping` |
| `gin-gonic/gin`, `net/http` | Go | `r.GET`, `http.HandleFunc` |
| `laravel/framework` | Laravel | `routes/web.php` |

Versão: pinada no manifesto (`flask==3.1.1`, `"express": "^4.18.2"`). Se for intervalo, reporte o intervalo.

## 4. Banco de dados e acesso a dados

| Sinal | Tecnologia |
|---|---|
| `import sqlite3` / `require('sqlite3')` / `better-sqlite3` | SQLite (acesso cru) |
| `psycopg2`, `pg`, `mysql2`, `PyMySQL` | PostgreSQL / MySQL (acesso cru) |
| `flask_sqlalchemy`, `SQLAlchemy`, `db.Model` | SQLAlchemy ORM |
| `mongoose`, `pymongo` | MongoDB |
| `sequelize`, `typeorm`, `prisma`, `knex` | ORMs / query builders Node |
| `:memory:` | banco em memória (dados perdidos a cada boot) |

**Tabelas/entidades:** extraia de `CREATE TABLE`, `db.Model` + `__tablename__`, schemas Mongoose, migrations. Liste os nomes.
**Seed:** procure `INSERT` iniciais, `seed.py`, `faker`. Anote se o boot depende de seed.

## 5. Domínio

Deduza do vocabulário: nomes das tabelas, rotas, modelos, variáveis.
Exemplos: `produtos/pedidos/itens_pedido` → *E-commerce*; `courses/enrollments/payments` → *LMS com checkout*; `tasks/users/categories` → *Task Manager*.
Escreva em uma linha: `<tipo de sistema> (<entidades principais>)`.

## 6. Arquitetura atual

Classifique com base em onde vivem rotas, regras de negócio e SQL/ORM:

| Classificação | Sinais |
|---|---|
| **Monolito em arquivo único / God file** | Rotas, SQL e regras no mesmo arquivo/classe |
| **Monolito parcial (2 arquivos)** | Rotas separadas de SQL, mas controller faz regra + validação + formatação e o model faz tudo |
| **Camadas parciais** | Existem pastas `models/ routes/ services/ utils/`, porém rotas contêm regra de negócio/queries, services quase vazios, config hardcoded |
| **MVC organizado** | Rotas finas → controllers → services/models; config externa; erros centralizados |

Verifique também: existe pasta de config? existe tratamento centralizado de erro? há testes? há composition root (ponto único onde dependências são montadas)?

## 7. Pontos de entrada e contrato

- Entry point: arquivo com `app.run`, `app.listen`, `if __name__ == "__main__"`, `main`, script `start` do `package.json`.
- Comando de execução: README, `package.json scripts`, `Procfile`.
- **Mapa de rotas:** método + caminho + arquivo:linha de cada rota (inclusive as registradas por `add_url_rule`, blueprints com `url_prefix`, routers aninhados). Anote parâmetros (`<int:id>`, `:id`), corpo esperado e status retornados. Esse mapa é o contrato que a Fase 3 precisa manter.
- Arquivos de exemplo de requisição: `api.http`, `*.postman_collection.json`, `curl` no README.

## 8. Checklist de saída da Fase 1

- [ ] Linguagem + framework + versão confirmados por manifesto **e** import
- [ ] Banco/ORM e lista de tabelas
- [ ] Domínio em uma linha
- [ ] Arquitetura classificada
- [ ] Contagem real de arquivos e LOC
- [ ] Mapa de rotas completo
- [ ] Comando de execução conhecido
