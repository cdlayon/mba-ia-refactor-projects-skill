const { HttpError } = require('./errors');

// Mantém o contrato original da API: corpo de erro em texto puro.
// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
  if (err instanceof HttpError) {
    return res.status(err.status).send(err.message);
  }
  if (err && err.type === 'entity.parse.failed') {
    return res.status(400).send('Bad Request');
  }
  console.error('[error]', err);
  return res.status(500).send('Erro interno do servidor');
}

function notFoundHandler(req, res) {
  res.status(404).send('Rota não encontrada');
}

// Express 4 não captura rejeições de handlers async: este wrapper encaminha para o errorHandler.
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

module.exports = { errorHandler, notFoundHandler, asyncHandler };
