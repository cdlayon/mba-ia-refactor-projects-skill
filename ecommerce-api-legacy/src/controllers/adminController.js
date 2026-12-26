const { BadRequestError, NotFoundError } = require('../middlewares/errors');

class AdminController {
  constructor({ reportService, users }) {
    this.reportService = reportService;
    this.users = users;
  }

  financialReport = async (req, res) => {
    res.json(await this.reportService.financialReport());
  };

  deleteUser = async (req, res) => {
    const id = Number(req.params.id);
    if (!Number.isInteger(id) || id <= 0) throw new BadRequestError('Bad Request');

    const deleted = await this.users.deleteCascade(id);
    if (!deleted) throw new NotFoundError('Usuário não encontrado');
    res.send('Usuário deletado com sucesso (matrículas e pagamentos removidos).');
  };
}

module.exports = AdminController;
