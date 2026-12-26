// Composition root: cria as dependências e as injeta. Nenhuma regra de negócio aqui.
const express = require('express');

const config = require('./config');
const { openDatabase } = require('./database/connection');
const { createSchema, seed } = require('./database/schema');
const {
  UserModel, CourseModel, EnrollmentModel, PaymentModel, AuditLogModel,
} = require('./models');
const passwordService = require('./services/passwordService');
const PaymentGateway = require('./services/paymentGateway');
const CacheService = require('./services/cacheService');
const CheckoutService = require('./services/checkoutService');
const ReportService = require('./services/reportService');
const CheckoutController = require('./controllers/checkoutController');
const AdminController = require('./controllers/adminController');
const { createRoutes } = require('./routes');
const { createAdminAuth } = require('./middlewares/adminAuth');
const { errorHandler, notFoundHandler } = require('./middlewares/errorHandler');

async function createApp() {
  const db = await openDatabase(config.dbPath);
  await createSchema(db);
  await seed(db, passwordService);

  const users = new UserModel(db);
  const enrollments = new EnrollmentModel(db);
  const checkoutService = new CheckoutService({
    db,
    users,
    courses: new CourseModel(db),
    enrollments,
    payments: new PaymentModel(db),
    auditLogs: new AuditLogModel(db),
    gateway: new PaymentGateway({ apiKey: config.paymentGatewayKey }),
    cache: new CacheService(),
    passwordService,
  });

  const app = express();
  app.use(express.json());
  app.use(createRoutes({
    checkoutController: new CheckoutController(checkoutService),
    adminController: new AdminController({ reportService: new ReportService({ enrollments }), users }),
    adminAuth: createAdminAuth(config.adminToken),
  }));
  app.use(notFoundHandler);
  app.use(errorHandler);

  return { app, db };
}

if (require.main === module) {
  createApp()
    .then(({ app }) => {
      app.listen(config.port, () => console.log(`LMS API rodando na porta ${config.port}...`));
    })
    .catch((err) => {
      console.error('Falha ao iniciar a aplicação:', err);
      process.exit(1);
    });
}

module.exports = { createApp };
