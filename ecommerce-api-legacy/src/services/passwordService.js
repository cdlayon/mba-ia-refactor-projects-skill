const crypto = require('crypto');
const config = require('../config');

// Hash com scrypt + salt aleatório (substitui o antigo badCrypto, que truncava base64).
function hash(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(password, salt, config.passwordKeyLength).toString('hex');
  return `${salt}:${derived}`;
}

function verify(password, stored) {
  if (!stored || !stored.includes(':')) return false;
  const [salt, expectedHex] = stored.split(':');
  const expected = Buffer.from(expectedHex, 'hex');
  const actual = crypto.scryptSync(password, salt, expected.length);
  return crypto.timingSafeEqual(expected, actual);
}

// Usada quando o checkout cria um usuário sem senha informada (sem senha padrão previsível).
function generateRandom() {
  return crypto.randomBytes(config.generatedPasswordBytes).toString('hex');
}

module.exports = { hash, verify, generateRandom };
