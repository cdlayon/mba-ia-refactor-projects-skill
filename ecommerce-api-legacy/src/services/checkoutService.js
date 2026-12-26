const config = require('../config');
const { BadRequestError, NotFoundError, UnauthorizedError } = require('../middlewares/errors');

// Regra de negócio do checkout: curso -> identidade -> cobrança -> matrícula + pagamento + auditoria.
class CheckoutService {
  constructor({ db, users, courses, enrollments, payments, auditLogs, gateway, cache, passwordService }) {
    Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, gateway, cache, passwordService });
  }

  async checkout({ name, email, password, courseId, card }) {
    const course = await this.courses.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const existingUser = await this.users.findByEmail(email);
    if (existingUser && !this.passwordService.verify(password || '', existingUser.pass)) {
      throw new UnauthorizedError('Credenciais inválidas');
    }

    const charge = this.gateway.charge(card, course.price);
    if (charge.status !== config.paymentStatus.PAID) throw new BadRequestError('Pagamento recusado');

    // Tudo ou nada: usuário novo, matrícula, pagamento e auditoria na mesma transação.
    const { userId, enrollmentId } = await this.db.transaction(async () => {
      const id = existingUser
        ? existingUser.id
        : await this.users.create({
          name,
          email,
          passwordHash: this.passwordService.hash(password || this.passwordService.generateRandom()),
        });
      const enrollment = await this.enrollments.create(id, course.id);
      await this.payments.create(enrollment, course.price, charge.status);
      await this.auditLogs.log(`Checkout curso ${course.id} por ${id}`);
      return { userId: id, enrollmentId: enrollment };
    });

    this.cache.set(`last_checkout_${userId}`, course.title);
    return { enrollmentId };
  }
}

module.exports = CheckoutService;
