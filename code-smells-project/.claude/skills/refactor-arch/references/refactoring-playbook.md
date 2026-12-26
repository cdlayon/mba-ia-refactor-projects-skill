# Playbook de Refatoração (Fase 3)

Cada padrão `P#` corresponde a anti-patterns do catálogo. Os exemplos usam Python/Flask e Node.js/Express, mas a **transformação** é a mesma em qualquer stack: traduza para a linguagem do projeto.

Ordem recomendada de aplicação: P1 → P2 → P8 → P3 → P5 → P4 → P9 → P7 → P10 → P6 → P13 → P12 → P11.

---

## P1 — Extrair configuração e segredos (AP-01, AP-08)

**Antes (Python)**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
db_path = "loja.db"
```
**Depois**
```python
# src/config/settings.py
import os

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
```
**Antes (Node)**
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_123", port: 3000 };
```
**Depois**
```js
// src/config/index.js
module.exports = {
  port: Number(process.env.PORT) || 3000,
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  dbPath: process.env.DB_PATH || ':memory:',
};
```
Passos: criar módulo de config → substituir literais → criar `.env.example` com os nomes (sem valores reais) → garantir `.env` no `.gitignore` → remover segredos de respostas (ex.: `/health`). Segredos já versionados devem ser considerados vazados (informe ao usuário que precisam ser rotacionados).

---

## P2 — Queries parametrizadas (AP-02)

**Antes**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
cursor.execute("SELECT * FROM produtos WHERE nome LIKE '%" + termo + "%'")
```
**Depois**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
cursor.execute("SELECT * FROM produtos WHERE nome LIKE ?", (f"%{termo}%",))
```
Query dinâmica: monte a lista de condições com **placeholders** e uma lista de parâmetros:
```python
conds, params = ["1=1"], []
if categoria:
    conds.append("categoria = ?"); params.append(categoria)
cursor.execute("SELECT * FROM produtos WHERE " + " AND ".join(conds), params)
```
(Só nomes de colunas/cláusulas fixas do código entram na string; valores do usuário **sempre** em `params`. Para ordenação dinâmica use allowlist.)

**Node:** `db.get("SELECT * FROM users WHERE email = ?", [email], cb)` (e nunca `` `... ${email}` ``).

---

## P3 — Quebrar God Class/File em camadas MVC (AP-03)

**Antes** — `AppManager.js` cria o banco, semeia dados, registra rotas e implementa checkout/relatório/delete.
**Depois**
```
src/
├── app.js                     # composition root
├── config/index.js
├── database/connection.js     # init + schema + seed
├── models/{User,Course,Enrollment,Payment,AuditLog}Model.js
├── services/{checkoutService,paymentGateway,cache}.js
├── controllers/{checkout,admin,user}Controller.js
├── routes/index.js
└── middlewares/errorHandler.js
```
Passos: 1) liste responsabilidades do arquivo; 2) crie um módulo por responsabilidade; 3) mova código **sem alterar comportamento**; 4) substitua o arquivo original por imports/composição; 5) apague o original quando vazio.
Python equivalente: `models.py` (4 entidades + relatório) → `models/produto_model.py`, `usuario_model.py`, `pedido_model.py`; `controllers.py` → um controller por domínio.

---

## P4 — Controller fino: mover lógica de negócio para model/service (AP-06)

**Antes (rota com regra, query e serialização)**
```python
@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    tasks = Task.query.all()
    for t in tasks:
        d = {...}                       # 20 linhas de serialização
        if t.due_date and t.due_date < datetime.utcnow() and t.status not in ('done','cancelled'):
            d['overdue'] = True
        user = User.query.get(t.user_id) ...
```
**Depois**
```python
# routes/task_routes.py  (só roteia)
task_bp.add_url_rule('/tasks', view_func=task_controller.list_tasks, methods=['GET'])

# controllers/task_controller.py
def list_tasks():
    return jsonify(task_service.list_tasks_with_relations()), 200

# models/task.py
def is_overdue(self, now=None):
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    return bool(self.due_date and self.due_date < now and self.status not in FINAL_STATUSES)
```
Regra prática: se o trecho funciona sem `request`/`res`, ele pertence ao model ou service. Efeitos colaterais (`print("ENVIANDO EMAIL")`) vão para um service de notificação injetado.

---

## P5 — Eliminar estado global; composition root + DI (AP-07, AP-08)

**Antes**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```
**Depois (conexão por requisição + app factory)**
```python
# src/database/connection.py
import sqlite3
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# src/app.py
def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    app.teardown_appcontext(close_db)
    init_db(app)
    register_routes(app)
    register_error_handlers(app)
    return app
```
**Node (DI por construtor)**
```js
// antes: this.db = new sqlite3.Database(':memory:') dentro de AppManager
// depois (app.js):
const db = await createDatabase(config);
const checkoutService = new CheckoutService({ userModel, courseModel, paymentGateway, cache });
const controller = new CheckoutController(checkoutService);
```
Caches/contadores de módulo (`globalCache`, `totalRevenue`) → instância de uma classe injetada (ou removida se sem uso).

---

## P6 — Tratamento de erros centralizado + logging (AP-09, AP-20)

**Antes (repetido em todo handler)**
```python
try:
    ...
except Exception as e:
    print("ERRO: " + str(e))
    return jsonify({"erro": str(e)}), 500
```
**Depois**
```python
# src/middlewares/error_handler.py
import logging
from flask import jsonify
logger = logging.getLogger(__name__)

class AppError(Exception):
    status_code = 500
    def __init__(self, message, status_code=None, extra=None):
        super().__init__(message)
        self.message = message
        if status_code: self.status_code = status_code
        self.extra = extra or {}

class ValidationError(AppError): status_code = 400
class NotFoundError(AppError):   status_code = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return jsonify({"erro": e.message, **e.extra}), e.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        logger.exception("Erro inesperado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
Controller: `raise NotFoundError("Produto não encontrado")` em vez de montar a resposta de erro.
**Node:**
```js
// middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  const status = err.status || 500;
  if (status === 500) console.error(err);       // ou logger
  res.status(status).json({ error: status === 500 ? 'Erro interno' : err.message });
};
// routes: wrapper para async  const wrap = fn => (req,res,next) => fn(req,res,next).catch(next);
```
Mantenha a **chave de erro e o status originais** da API (`erro` vs `error`). Substitua `print` por `logging`/logger e nunca logue dados sensíveis (cartão, senha).

---

## P7 — Eliminar N+1 (AP-11)

**Antes**
```python
for row in pedidos:
    itens = cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in itens:
        prod = cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**Depois (1 query com JOIN, agrupamento em memória)**
```python
rows = db.execute("""
  SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
         i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
  FROM pedidos p
  LEFT JOIN itens_pedido i ON i.pedido_id = p.id
  LEFT JOIN produtos pr ON pr.id = i.produto_id
  WHERE (? IS NULL OR p.usuario_id = ?)
  ORDER BY p.id""", (usuario_id, usuario_id)).fetchall()
pedidos = {}
for r in rows:
    ped = pedidos.setdefault(r["id"], {..., "itens": []})
    if r["produto_id"] is not None:
        ped["itens"].append({"produto_id": r["produto_id"], "produto_nome": r["produto_nome"] or "Desconhecido", ...})
```
**SQLAlchemy:** `Task.query.options(joinedload(Task.user), joinedload(Task.category))` / `selectinload`; contagens por usuário com `GROUP BY` em vez de `len(u.tasks)` em loop; relatório de contagem por status com um único `GROUP BY status`.
**Node:** substitua `forEach` aninhado por uma query com `JOIN` ou `Promise.all` sobre queries em lote (`WHERE id IN (...)`).

---

## P8 — Hash de senhas seguro e sem vazar credenciais (AP-04)

**Antes**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
... "senha": row["senha"]   # devolvido na API
```
```js
function badCrypto(pwd) { let hash = ""; for (...) hash += Buffer.from(pwd).toString('base64').substring(0,2); return hash.substring(0,10); }
```
**Depois**
```python
from werkzeug.security import generate_password_hash, check_password_hash
self.password = generate_password_hash(pwd)          # salt + pbkdf2/scrypt
def check_password(self, pwd): return check_password_hash(self.password, pwd)
# to_dict() NÃO inclui password; seeds também passam por generate_password_hash
```
```js
const crypto = require('crypto');
const hashPassword = (pwd) => { const salt = crypto.randomBytes(16).toString('hex'); return `${salt}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`; };
const verifyPassword = (pwd, stored) => { const [salt, h] = stored.split(':'); return crypto.timingSafeEqual(Buffer.from(h,'hex'), crypto.scryptSync(pwd, salt, 64)); };
```
Migração transparente de hash legado (MD5/texto puro) sem forçar reset:
```python
def check_password(self, pwd):
    if re.fullmatch(r'[0-9a-f]{32}', self.password or ''):          # hash MD5 legado
        if hmac.compare_digest(self.password, hashlib.md5(pwd.encode(), usedforsecurity=False).hexdigest()):
            self.set_password(pwd)                                    # re-hash seguro; o chamador faz commit
            return True
        return False
    return check_password_hash(self.password, pwd)
``` Elimine senhas default (`|| "123456"`): exigir senha ou gerar token aleatório. Compatibilidade: se o banco legado tem hashes antigos, informe que usuários precisarão redefinir.

---

## P9 — Extrair validação e remover duplicação (AP-12, AP-13)

**Antes** — mesmas 10 linhas de `if "nome" not in dados` em criar e atualizar; regex de e-mail em dois arquivos.
**Depois**
```python
# src/validators/produto_validator.py
def validate_produto(dados, partial=False):
    if not isinstance(dados, dict): raise ValidationError("Dados inválidos")
    for campo in ("nome", "preco", "estoque"):
        if campo not in dados: raise ValidationError(f"{CAMPOS[campo]} é obrigatório")
    if not isinstance(dados["preco"], (int, float)) or dados["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    ...
    return {"nome": dados["nome"].strip(), ...}
```
O controller chama `validate_*` e passa dados limpos ao model. Reaproveite helpers existentes (`utils/helpers.py`) em vez de reimplementar nas rotas; apague o que continuar morto. Valide tipos (não só presença) para que entrada ruim vire **400**, não 500. `int(request.args[...])` → helper `parse_int(value, name)` que lança `ValidationError`.

---

## P10 — Async/await, transações e integridade (AP-14, AP-15)

**Antes (callback hell, sem transação, contadores manuais)**
```js
this.db.get(sql, [cid], (err, course) => {
  this.db.get(sql2, [e], (err, user) => {
    this.db.run(insertEnrollment, [..], function(err) {
      self.db.run(insertPayment, [..], function(err) { ... coursesPending-- ...
```
**Depois**
```js
// database/connection.js: wrappers promisificados
const run = (sql, p=[]) => new Promise((ok, ko) => db.run(sql, p, function (e) { e ? ko(e) : ok(this); }));
const get = (sql, p=[]) => new Promise((ok, ko) => db.get(sql, p, (e, r) => e ? ko(e) : ok(r)));
const all = (sql, p=[]) => new Promise((ok, ko) => db.all(sql, p, (e, r) => e ? ko(e) : ok(r)));

// services/checkoutService.js
async checkout({ name, email, password, courseId, card }) {
  const course = await this.courses.findActive(courseId);
  if (!course) throw new NotFoundError('Curso não encontrado');
  await this.db.run('BEGIN');
  try {
    const user = await this.users.findOrCreate({ name, email, password });
    const charge = this.gateway.charge(card, course.price);
    if (charge.status !== 'PAID') throw new HttpError(400, 'Pagamento recusado');
    const enrollment = await this.enrollments.create(user.id, course.id);
    await this.payments.create(enrollment.id, course.price, charge.status);
    await this.audit.log(`Checkout curso ${course.id} por ${user.id}`);
    await this.db.run('COMMIT');
    return enrollment;
  } catch (e) { await this.db.run('ROLLBACK'); throw e; }
}
```
**Python/SQL:** envolva escritas multi-passo em transação (`try: ...; db.commit() except: db.rollback(); raise`). **DELETE em cascata:** apague filhos (`payments` → `enrollments` → `users`) na mesma transação ou declare `FOREIGN KEY ... ON DELETE CASCADE` (+ `PRAGMA foreign_keys = ON`). Na validação, confirme que a mensagem/status original da rota foi mantida.

---

## P11 — Constantes, nomes e código morto (AP-17, AP-18, AP-19, AP-12)

**Antes**
```python
if faturamento > 10000: desconto = faturamento * 0.1
elif faturamento > 5000: desconto = faturamento * 0.05
```
**Depois**
```python
# config/settings.py
DESCONTO_FAIXAS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
def calcular_desconto(valor):
    return next((valor * pct for limite, pct in DESCONTO_FAIXAS if valor > limite), 0)
```
- Listas repetidas (`['pending','in_progress','done','cancelled']`) → uma constante (`VALID_STATUSES`) importada onde necessário.
- Nomes: `u,e,p,cid,cc` → `name,email,password,courseId,card` internamente; **o contrato do payload (`usr`, `eml`, `c_id`) permanece**, mapeado no controller.
- Remova imports sem uso, funções/exports mortos (confirme com busca de referências antes) e atribuições sem leitura.
- Mapeamento row→dict repetido → função única `row_to_dict(row)` / `to_dict()` no model.

---

## P12 — Substituir APIs deprecated (AP-16)

| Antes | Depois |
|---|---|
| `datetime.utcnow()` | `datetime.now(timezone.utc)` — se a coluna é *naive*, use helper `utcnow()` central: `datetime.now(timezone.utc).replace(tzinfo=None)` para manter compatibilidade |
| `Model.query.get(id)` | `db.session.get(Model, id)` |
| `default=datetime.utcnow` (coluna) | `default=lambda: datetime.now(timezone.utc)` |
| `new Buffer(s)` | `Buffer.from(s)` |
| `hashlib.md5` p/ senha | P8 |
| `res.send(500, "x")` | `res.status(500).send("x")` |
| `body-parser` | `express.json()` |
| `@app.before_first_request` | init no `create_app()` |

Aplique substituição **em todos os arquivos** (busca global) e rode a aplicação para confirmar que não restam `DeprecationWarning` (`python -W error::DeprecationWarning` quando viável).

---

## P13 — Endpoints perigosos e autenticação (AP-05, AP-10)

**Antes**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])      # SQL arbitrário
@app.route("/admin/reset-db", methods=["POST"]) ...  # sem autenticação
```
**Depois**
```python
# Remover /admin/query (não existe versão segura de "executar SQL do cliente").
# Proteger operações administrativas legítimas:
def require_admin(f):
    @wraps(f)
    def wrapper(*a, **kw):
        token = current_app.config.get("ADMIN_TOKEN")
        if not token or not hmac.compare_digest(request.headers.get("X-Admin-Token", ""), token):
            raise AppError("Acesso negado", 403)
        return f(*a, **kw)
    return wrapper
```
- `debug`/`host` por config (default `debug=False`, `127.0.0.1`).
- Token fake (`'fake-jwt-token-'+id`) → token assinado (Flask: `itsdangerous.URLSafeTimedSerializer(SECRET_KEY).dumps({'id': u.id, 'role': u.role})` + decorator que lê `Authorization: Bearer`) ou JWT assinado (`PyJWT`/`jsonwebtoken`) com `SECRET_KEY` da config, **ou** no mínimo documentar a limitação se adicionar dependência fugir do escopo. Rotas administrativas/financeiras devem exigir um mecanismo (header com token de admin).
- Registre toda remoção/restrição em **Breaking / Security Changes**.

---

## Verificação pós-transformação (cada padrão)

1. Busque novamente os sinais do catálogo correspondentes (`grep`) — devem sumir.
2. Suba a aplicação e exercite as rotas afetadas.
3. Compare status e chaves JSON com o contrato da Fase 1.
