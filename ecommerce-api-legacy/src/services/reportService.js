const config = require('../config');

// Monta o relatório financeiro em memória a partir de uma única query com JOIN.
class ReportService {
  constructor({ enrollments }) {
    this.enrollments = enrollments;
  }

  async financialReport() {
    const rows = await this.enrollments.listFinancialRows();
    const byCourse = new Map();

    for (const row of rows) {
      if (!byCourse.has(row.course_id)) {
        byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
      }
      if (row.enrollment_id === null) continue; // curso sem matrículas

      const entry = byCourse.get(row.course_id);
      if (row.payment_status === config.paymentStatus.PAID) entry.revenue += row.amount;
      entry.students.push({
        student: row.student_name || 'Unknown',
        paid: row.amount || 0,
      });
    }
    return [...byCourse.values()];
  }
}

module.exports = ReportService;
