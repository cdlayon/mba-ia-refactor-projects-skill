// Configuração central. Nenhum segredo no código: tudo vem de variáveis de ambiente (ver .env.example).
const toNumber = (value, fallback) => (Number.isFinite(Number(value)) && value !== undefined && value !== '' ? Number(value) : fallback);

module.exports = {
  port: toNumber(process.env.PORT, 3000),
  dbPath: process.env.DB_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  // Rotas administrativas só funcionam com ADMIN_TOKEN definido (header X-Admin-Token).
  adminToken: process.env.ADMIN_TOKEN || '',

  paymentStatus: { PAID: 'PAID', DENIED: 'DENIED' },
  // Regra do gateway simulado: cartões iniciados por este prefixo são aprovados.
  approvedCardPrefix: '4',
  passwordKeyLength: 64,
  generatedPasswordBytes: 16,
};
