/** Visual fixture for the admin preview. Never persisted or sent to the API. */
export const demoUserProfile = {
  profile: {
    id: 0,
    full_name: 'Elvis Vladimir Cordova Llerena',
    email: 'elvis.demo@example.com',
    phone: '+51 999 000 000',
    country: 'Perú',
    role: 'USER',
    kyc_status: 'SIN ENVIAR',
    last_login_ip: '192.0.2.10',
    last_login_at: '2026-12-04T12:36:00Z',
    created_at: '2026-11-24T12:00:00Z',
    can_buy: true, can_sell: true, can_send: true, can_swap: true,
    can_stake: true, is_active: true, dashboard_note: '',
  },
  accounts: ['USDT', 'BTC', 'ETH', 'USDC', 'BNB', 'XRP', 'SOL', 'TRX', 'DOGE'].map((currency, index) => ({
    id: index + 1, type: 'main', currency,
    balance: currency === 'USDT' ? '52698.00000000' : '0.00000000',
  })),
  deposit_wallets: ['USDT', 'BTC', 'ETH', 'USDC', 'BNB', 'XRP', 'SOL', 'TRX', 'DOGE'].map(currency => ({
    currency, network: 'DEMO', address: `demo_${currency.toLowerCase()}_sin_direccion_real`,
  })),
  documents: [],
  payment_methods: [],
  transactions: [{ id: 1, kind: 'deposit', amount: '52698.00000000', currency: 'USDT', status: 'completed', note: 'Liberación de fondos', created_at: '2026-11-25T13:55:00Z' }],
  transaction_count: 1,
};
