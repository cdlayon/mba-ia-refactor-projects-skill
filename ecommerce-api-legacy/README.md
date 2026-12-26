# ecommerce-api-legacy (refatorado para MVC)

LMS API (com fluxo de checkout) em Node.js/Express refatorada pela skill `refactor-arch`.

## Como rodar

```bash
npm install
npm start          # defina ADMIN_TOKEN para habilitar as rotas administrativas
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória (`DB_PATH` permite apontar para um arquivo) e carrega seeds no boot. Exemplos de requisições em `api.http`; variáveis em `.env.example`.

## Estrutura

```
src/
├── app.js                  # composition root (createApp + listen)
├── config/index.js         # env + constantes
├── database/               # connection.js (promisificado, transações), schema.js (schema + seed)
├── models/index.js         # User, Course, Enrollment, Payment, AuditLog
├── services/               # checkoutService, reportService, paymentGateway, passwordService, cacheService
├── controllers/            # checkoutController, adminController
├── routes/index.js         # roteamento
└── middlewares/            # errorHandler, errors, adminAuth
```

## Mudanças que alteram o contrato (segurança)

- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token` (valor de `ADMIN_TOKEN`; sem a variável, 403).
- Checkout para e-mail já cadastrado agora exige `pwd` correto (401 caso contrário). Usuário novo sem `pwd` recebe senha aleatória (antes: `123456`).
- Senhas usam scrypt com salt (antes: `badCrypto`). O log não imprime mais cartão completo nem chave do gateway.
- `DELETE /api/users/:id` remove pagamentos e matrículas do usuário (antes deixava dados órfãos) e responde 404 se o usuário não existe.
- Cobrança recusada não cria mais usuário.