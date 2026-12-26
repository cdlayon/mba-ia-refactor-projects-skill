// Erros HTTP tipados lançados por services/controllers e traduzidos pelo errorHandler.
class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

class BadRequestError extends HttpError {
  constructor(message = 'Bad Request') { super(400, message); }
}

class UnauthorizedError extends HttpError {
  constructor(message = 'Credenciais inválidas') { super(401, message); }
}

class ForbiddenError extends HttpError {
  constructor(message = 'Acesso negado') { super(403, message); }
}

class NotFoundError extends HttpError {
  constructor(message = 'Não encontrado') { super(404, message); }
}

module.exports = { HttpError, BadRequestError, UnauthorizedError, ForbiddenError, NotFoundError };
