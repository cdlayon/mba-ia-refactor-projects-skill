// Models: toda a persistência fica aqui (queries parametrizadas). Cada model recebe a conexão por DI.

class UserModel {
  constructor(db) { this.db = db; }

  findByEmail(email) {
    return this.db.get('SELECT id, name, email, pass FROM users WHERE email = ?', [email]);
  }

  findById(id) {
    return this.db.get('SELECT id, name, email FROM users WHERE id = ?', [id]);
  }

  async create({ name, email, passwordHash }) {
    const { lastID } = await this.db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
    return lastID;
  }

  // Remove pagamentos, matrículas e o usuário na mesma transação (sem dados órfãos).
  deleteCascade(id) {
    return this.db.transaction(async () => {
      await this.db.run(
        'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id],
      );
      await this.db.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
      const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [id]);
      return changes > 0;
    });
  }
}

class CourseModel {
  constructor(db) { this.db = db; }

  findActiveById(id) {
    return this.db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]);
  }
}

class EnrollmentModel {
  constructor(db) { this.db = db; }

  async create(userId, courseId) {
    const { lastID } = await this.db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
    return lastID;
  }

  // Uma única query (JOIN) substitui as consultas aninhadas por curso/matrícula (N+1).
  listFinancialRows() {
    return this.db.all(`
      SELECT c.id AS course_id, c.title AS course_title,
             e.id AS enrollment_id, u.name AS student_name,
             p.amount AS amount, p.status AS payment_status
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u ON u.id = e.user_id
      LEFT JOIN payments p ON p.enrollment_id = e.id
      ORDER BY c.id, e.id`);
  }
}

class PaymentModel {
  constructor(db) { this.db = db; }

  create(enrollmentId, amount, status) {
    return this.db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]);
  }
}

class AuditLogModel {
  constructor(db) { this.db = db; }

  log(action) {
    return this.db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
  }
}

module.exports = { UserModel, CourseModel, EnrollmentModel, PaymentModel, AuditLogModel };
