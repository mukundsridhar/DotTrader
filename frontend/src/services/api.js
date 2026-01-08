import axios from 'axios'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const statusAPI = {
  getStatus: () => api.get('/status'),
}

export const positionsAPI = {
  getPositions: () => api.get('/positions'),
}

export const tradesAPI = {
  getTrades: (params) => api.get('/trades', { params }),
}

export const signalsAPI = {
  getSignals: (params) => api.get('/signals', { params }),
}

export const strategyAPI = {
  getStrategies: () => api.get('/strategy'),
  getStrategy: (name) => api.get(`/strategy/${name}`),
  updateStrategy: (data) => api.post('/strategy', data),
}

export const tradingAPI = {
  startTrading: (data) => api.post('/trading/start', data),
  stopTrading: () => api.post('/trading/stop'),
}

export const backtestAPI = {
  runBacktest: (data) => api.post('/backtest/run', data),
  getResults: (params) => api.get('/backtest/results', { params }),
  getResult: (id) => api.get(`/backtest/results/${id}`),
}

export const configAPI = {
  getEnvVars: () => api.get('/config'),
  getEnvVar: (key) => api.get(`/config/${key}`),
  updateEnvVar: (key, value) => api.post('/config/update', { key, value }),
  updateMultipleEnvVars: (variables) => api.post('/config/update-multiple', { variables }),
  reloadConfig: () => api.post('/config/reload'),
}

export const symbolConfigAPI = {
  getAllConfigs: () => api.get('/symbol-config'),
  getConfig: (symbol) => api.get(`/symbol-config/${symbol}`),
  createConfig: (data) => api.post('/symbol-config', data),
  updateConfig: (symbol, data) => api.put(`/symbol-config/${symbol}`, data),
  deleteConfig: (symbol) => api.delete(`/symbol-config/${symbol}`),
  validateSymbol: (symbol) => api.get(`/symbol-config/validate/${symbol}`),
}

export const paperAccountAPI = {
  getAccount: () => api.get('/paper-account'),
  updateBalance: (balance) => api.put('/paper-account/balance', { balance }),
  adjustBalance: (amount, reason) => api.post('/paper-account/adjust', { amount, reason }),
  resetAccount: (initialBalance) => api.post('/paper-account/reset', { initial_balance: initialBalance }),
}

export const globalConfigAPI = {
  getConfig: () => api.get('/global-config'),
  updateConfig: (data) => api.put('/global-config', data),
  getSymbols: () => api.get('/global-config/symbols'),
  updateSymbols: (symbols) => api.put('/global-config/symbols', { symbols }),
  addSymbol: (symbol) => api.post('/global-config/symbols/add', null, { params: { symbol } }),
  removeSymbol: (symbol) => api.delete(`/global-config/symbols/${symbol}`),
}

export default api

