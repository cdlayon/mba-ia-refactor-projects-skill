const { BadRequestError } = require('../middlewares/errors');

class CheckoutController {
  constructor(checkoutService) {
    this.checkoutService = checkoutService;
  }

  // O contrato do payload é mantido (usr, eml, pwd, c_id, card); aqui ele é mapeado para nomes claros.
  checkout = async (req, res) => {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body || {};
    if (!name || !email || !courseId || !card) throw new BadRequestError('Bad Request');

    const { enrollmentId } = await this.checkoutService.checkout({ name, email, password, courseId, card });
    res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  };
}

module.exports = CheckoutController;
