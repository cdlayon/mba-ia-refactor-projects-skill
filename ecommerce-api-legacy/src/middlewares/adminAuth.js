const crypto = require('crypto');
const { ForbiddenError } = require('./errors');

// Protege rotas administrativas com o header X-Admin-Token (valor vindo de ADMIN_TOKEN).
function createAdminAuth(adminToken) {
  return function adminAuth(req, res, next) {
    const received = Buffer.from(String(req.get('X-Admin-Token') || ''));
    const expected = Buffer.from(adminToken || '');
    const valid = expected.length > 0
      && received.length === expected.length
      && crypto.timingSafeEqual(received, expected);
    if (!valid) return next(new ForbiddenError());
    return next();
  };
}

module.exports = { createAdminAuth };
