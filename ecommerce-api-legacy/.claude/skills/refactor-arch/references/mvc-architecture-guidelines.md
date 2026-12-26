# Guidelines de Arquitetura — MVC alvo (Fase 3)

## Princípios

1. **Separação de responsabilidades:** cada camada tem uma razão para mudar.
2. **Dependências apontam para dentro:** `routes → controllers → (services) → models → database`. Nunca o contrário (um model não importa controller; controller não importa rota).
3. **Composition root único:** um ponto cria config, conexão, e registra rotas/middlewares. Sem estado global mutável.
4. **Configuração externa:** nada de segredos/hosts/portas hardcoded; tudo via módulo de config + variáveis de ambiente.
5. **Contrato externo preservado:** rotas, métodos, status e JSON iguais ao original (exceto correções de segurança listadas).

## As camadas

### Models (dados e regras do domínio)
- **Responsabilidade:** representar entidades, acessar o banco (queries parametrizadas/ORM), serializar entidade → dict, regras que dependem só do dado (ex.: `Task.is_overdue()`).
- **Pode:** importar database/config. Lançar erros de domínio.
- **Não pode:** conhecer HTTP (`request`, `res`, `jsonify`), formatar resposta, enviar notificações, ler variáveis de ambiente diretamente.
- **Em ORM (SQLAlchemy/Mongoose):** o model é a classe mapeada + queries de repositório; em SQL cru: um módulo por entidade (`produto_model`) com funções/ classe.

### Views / Routes (apresentação e roteamento)
- **Responsabilidade:** mapear `método + caminho` para um método de controller; declarar blueprints/routers; (em APIs JSON, a "view" é a serialização da resposta).
- **Não pode:** conter regra de negócio, queries, validação complexa. Um handler de rota deve caber em ~5 linhas.

### Controllers (fluxo da aplicação)
- **Responsabilidade:** receber a requisição, validar entrada (via validadores), orquestrar models/services, decidir status HTTP e montar a resposta.
- **Pode:** usar `request`/`req`, chamar services e models, lançar `AppError` (400/404/409...).
- **Não pode:** escrever SQL, tratar `try/except` genérico em cada handler (use middleware de erro), conter segredos.
- **Controller fino:** regras de negócio reutilizáveis (cálculo de total do pedido, status overdue, desconto) ficam no model ou em um **service** (`services/`), de modo que sejam testáveis sem HTTP.

### Services (opcional, quando há regra ou integração)
- Regras que envolvem várias entidades (checkout, criar pedido + baixar estoque) e integrações externas (e-mail, gateway de pagamento). Recebem dependências por parâmetro/construtor (DI).

### Config
- `config/settings` (ou `config/index.js`): carrega env com defaults de **desenvolvimento seguros**; expõe constantes de negócio (status válidos, faixas de desconto, tamanhos máximos).
- `.env.example` documenta variáveis. `.env` fica no `.gitignore`.

### Middlewares / Errors
- Handler global de erros (formato único `{"erro": "..."}`/`{"error": "..."}` — **mantenha a chave que a API original usava**), 404 genérico, logging de requisição, CORS.
- Erros de domínio tipados: `ValidationError(400)`, `NotFoundError(404)`, `ConflictError(409)`, `AuthError(401/403)`.
- Nunca devolver stack trace/`str(e)` de exceções inesperadas; logar e responder mensagem genérica com 500.

## Estruturas alvo sugeridas

### Python / Flask — monolito sem camadas (padrão "src/")
```
projeto/
├── app.py                      # entry point fino: from src.app import create_app
├── requirements.txt
├── .env.example
└── src/
    ├── app.py                  # create_app() — composition root
    ├── config/settings.py
    ├── database/connection.py  # conexão por requisição + schema/seed
    ├── models/<entidade>_model.py
    ├── controllers/<dominio>_controller.py
    ├── views/routes.py         # registra rotas -> controllers
    ├── services/               # (opcional) notificações, integrações
    └── middlewares/error_handler.py
```

### Python / Flask — projeto já em camadas (models/ routes/ services/ utils/)
Mantenha o que existe; **adicione/mova**, não recrie:
```
projeto/
├── app.py                      # entry point fino (create_app)
├── config.py | config/settings.py   # NOVO: config/env
├── database.py
├── models/                     # + queries/regras de domínio (is_overdue, serialização)
├── controllers/                # NOVO: fluxo (extraído de routes/)
├── routes/                     # SÓ roteamento (Blueprints) -> controllers
├── services/                   # regras multi-entidade e integrações (ex.: task_service, report_service)
├── middlewares/error_handler.py# NOVO
└── utils/                      # só utilitários puros; remova mortos
```

### Node.js / Express
```
projeto/
├── package.json
├── .env.example
└── src/
    ├── app.js                  # entry point: monta e dá listen
    ├── config/index.js         # env + constantes
    ├── database/connection.js  # init + schema/seed (promisificado)
    ├── models/<entidade>Model.js
    ├── services/               # checkout, pagamento, cache (injetados)
    ├── controllers/<dominio>Controller.js
    ├── routes/index.js         # express.Router -> controllers
    └── middlewares/errorHandler.js
```
`app.js` apenas instancia dependências (composition root), registra `express.json()`, rotas e o errorHandler e chama `listen`. Para facilitar testes, exporte `createApp()` separado do `listen`.

### Outras stacks (mapeamento)
| Conceito | Django | Spring | Laravel | Go |
|---|---|---|---|---|
| Model | `models.py` | `@Entity` + `Repository` | Eloquent Model | struct + repository |
| Controller | `views.py` (class/func) | `@RestController` | `Controller` | handler |
| Route/View | `urls.py` | `@RequestMapping` | `routes/api.php` | router |
| Config | `settings.py` | `application.yml` | `.env` + `config/` | `config.Load()` |
| Erro global | middleware/`exception_handler` | `@ControllerAdvice` | `Handler.php` | middleware |

## Regras de adaptação por nível de organização

| Situação | O que fazer |
|---|---|
| Arquivo único / God class | Criar todas as camadas; dividir por domínio/entidade |
| 2 arquivos (controllers + models) | Dividir cada arquivo por entidade; extrair rotas, config, erros |
| Já tem pastas | Preservar nomes e imports que funcionam; mover regras de `routes/` para `controllers/` + `services/`; `routes/` só mapeia; centralizar erros; extrair config; consolidar helpers duplicados |

## Checklist de conformidade (use na validação)

- [ ] Config em módulo próprio; nenhum segredo literal
- [ ] Models isolam todo acesso a dados; nenhuma query fora deles
- [ ] Rotas só roteiam
- [ ] Controllers sem SQL e sem `try/except` repetido
- [ ] Erros tratados por middleware único
- [ ] Entry point claro e fino
- [ ] Nenhum estado global mutável (conexão por requisição / injetada)
- [ ] App sobe e **todos** os endpoints originais respondem
