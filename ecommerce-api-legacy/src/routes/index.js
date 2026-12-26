const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

// Roteamento: só mapeia método + caminho para controllers. Sem lógica.
function createRoutes({ checkoutController, adminController, adminAuth }) {
  const router = express.Router();

  router.post('/api/checkout', asyncHandler(checkoutController.checkout));
  router.get('/api/admin/financial-report', adminAuth, asyncHandler(adminController.financialReport));
  router.delete('/api/users/:id', adminAuth, asyncHandler(adminController.deleteUser));

  return router;
}

module.exports = { createRoutes };
