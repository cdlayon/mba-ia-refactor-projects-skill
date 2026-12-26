const sqlite3 = require('sqlite3');

// Wrapper promisificado sobre a conexão SQLite (substitui os callbacks aninhados).
class Database {
  constructor(raw) {
    this.raw = raw;
    this.txLock = Promise.resolve();
  }

  run(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        return resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }

  // Executa `fn` dentro de uma transação. Transações são serializadas porque há uma única conexão.
  async transaction(fn) {
    const previous = this.txLock;
    let release;
    this.txLock = new Promise((resolve) => { release = resolve; });
    await previous;
    try {
      await this.run('BEGIN');
      const result = await fn();
      await this.run('COMMIT');
      return result;
    } catch (err) {
      await this.run('ROLLBACK').catch(() => {});
      throw err;
    } finally {
      release();
    }
  }

  close() {
    return new Promise((resolve, reject) => this.raw.close((err) => (err ? reject(err) : resolve())));
  }
}

function openDatabase(path) {
  return new Promise((resolve, reject) => {
    const raw = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(new Database(raw))));
  });
}

module.exports = { openDatabase, Database };
