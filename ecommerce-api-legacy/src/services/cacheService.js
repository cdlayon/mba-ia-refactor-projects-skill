// Cache em memória por instância (injetada). Substitui o globalCache de módulo.
class CacheService {
  constructor(logger = console) {
    this.store = new Map();
    this.logger = logger;
  }

  set(key, value) {
    this.logger.log(`[cache] set ${key}`);
    this.store.set(key, value);
  }

  get(key) {
    return this.store.get(key);
  }
}

module.exports = CacheService;
