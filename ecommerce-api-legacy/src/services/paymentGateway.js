const config = require('../config');

// Gateway simulado: aprova cartões iniciados pelo prefixo configurado.
class PaymentGateway {
  constructor({ apiKey, logger = console } = {}) {
    this.apiKey = apiKey;
    this.logger = logger;
  }

  charge(card, amount) {
    // Nunca logar o número completo do cartão nem a chave do gateway.
    this.logger.log(`[payment] cobrança de ${amount} no cartão final ${String(card).slice(-4)}`);
    const approved = String(card).startsWith(config.approvedCardPrefix);
    return { status: approved ? config.paymentStatus.PAID : config.paymentStatus.DENIED };
  }
}

module.exports = PaymentGateway;
