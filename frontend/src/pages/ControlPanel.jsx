import { useState, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { tradingAPI, statusAPI, symbolConfigAPI, paperAccountAPI, globalConfigAPI } from '../services/api'

function ControlPanel() {
  const queryClient = useQueryClient()

  const [symbolInput, setSymbolInput] = useState('')
  const [validationError, setValidationError] = useState('')
  const [isValidating, setIsValidating] = useState(false)
  const [showBalanceEdit, setShowBalanceEdit] = useState(false)
  const [newBalance, setNewBalance] = useState('')
  // Always use VuManChu Cipher B strategy
  const selectedStrategy = 'VuManChuCipher_B'

  // Fetch system status (includes trading engine state)
  const { data: statusData } = useQuery({
    queryKey: ['status'],
    queryFn: () => statusAPI.getStatus().then(res => res.data),
    refetchInterval: 5000, // Poll every 5 seconds for live status
  })

  // Fetch symbols from database
  const { data: symbolsData } = useQuery({
    queryKey: ['symbols'],
    queryFn: () => globalConfigAPI.getSymbols().then(res => res.data),
  })

  // Fetch symbol configurations
  const { data: symbolConfigs } = useQuery({
    queryKey: ['symbol-configs'],
    queryFn: () => symbolConfigAPI.getAllConfigs().then(res => res.data),
  })

  // Fetch paper account (only in paper mode)
  const { data: paperAccount } = useQuery({
    queryKey: ['paper-account'],
    queryFn: () => paperAccountAPI.getAccount().then(res => res.data),
    enabled: statusData?.trading_mode === 'paper',
    refetchInterval: 10000, // Refresh every 10 seconds
  })

  // Get symbols list from query data
  const symbolsList = symbolsData?.symbols || []

  const startTradingMutation = useMutation({
    mutationFn: (data) => tradingAPI.startTrading(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['status'])
      alert('Trading engine started successfully!')
    },
    onError: (error) => {
      alert(`Error starting trading: ${error.response?.data?.detail || error.message}`)
    },
  })

  const stopTradingMutation = useMutation({
    mutationFn: () => tradingAPI.stopTrading(),
    onSuccess: () => {
      queryClient.invalidateQueries(['status'])
      alert('Trading engine stopped successfully!')
    },
    onError: (error) => {
      alert(`Error stopping trading: ${error.response?.data?.detail || error.message}`)
    },
  })

  const updateBalanceMutation = useMutation({
    mutationFn: (balance) => paperAccountAPI.updateBalance(balance),
    onSuccess: () => {
      queryClient.invalidateQueries(['paper-account'])
      setShowBalanceEdit(false)
      setNewBalance('')
    },
    onError: (error) => {
      alert(`Error updating balance: ${error.response?.data?.detail || error.message}`)
    },
  })

  const resetAccountMutation = useMutation({
    mutationFn: (initialBalance) => paperAccountAPI.resetAccount(initialBalance),
    onSuccess: () => {
      queryClient.invalidateQueries(['paper-account'])
      alert('Paper account has been reset!')
    },
    onError: (error) => {
      alert(`Error resetting account: ${error.response?.data?.detail || error.message}`)
    },
  })

  const handleAddSymbol = async () => {
    const trimmed = symbolInput.trim().toUpperCase()

    // Basic client-side checks
    if (!trimmed) {
      setValidationError('Symbol cannot be empty')
      return
    }

    // Allow letters, numbers, dots, dashes, underscores (e.g., BRK.B, BF-A)
    if (!/^[A-Z0-9.\-_]{1,10}$/.test(trimmed)) {
      setValidationError('Invalid format (max 10 chars: letters, numbers, . - _ allowed)')
      return
    }

    // Validate with API
    setIsValidating(true)
    setValidationError('')

    try {
      const response = await symbolConfigAPI.validateSymbol(trimmed)
      const result = response.data

      if (!result.valid) {
        setValidationError(result.error || 'Invalid stock symbol')
        setIsValidating(false)
        return
      }

      // Use the normalized symbol returned by the API (e.g., BRK.B -> BRK-B)
      const symbolToAdd = result.symbol

      // Check if normalized symbol already exists
      if (symbolsList.includes(symbolToAdd)) {
        setValidationError('Symbol already added')
        setIsValidating(false)
        return
      }

      // Add symbol to database
      await globalConfigAPI.addSymbol(symbolToAdd)

      // Refresh symbols list from database
      queryClient.invalidateQueries(['symbols'])

      setSymbolInput('')
      setValidationError('')
      setIsValidating(false)

      // Show info message if symbol was normalized (e.g., BRK.B -> BRK-B)
      if (result.normalized) {
        console.log(`Symbol normalized: ${result.original_symbol} -> ${result.symbol}`)
      }

    } catch (error) {
      const errorMsg = error.response?.data?.detail || 'Failed to add symbol. Please try again.'
      setValidationError(errorMsg)
      setIsValidating(false)
    }
  }

  const handleRemoveSymbol = async (symbolToRemove) => {
    try {
      await globalConfigAPI.removeSymbol(symbolToRemove)
      // Refresh symbols list from database
      queryClient.invalidateQueries(['symbols'])
    } catch (error) {
      alert(`Error removing symbol: ${error.response?.data?.detail || error.message}`)
    }
  }

  const handleSymbolInputKeyPress = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      handleAddSymbol()
    }
  }

  const handleStartTrading = () => {
    if (symbolsList.length === 0) {
      alert('Please add at least one symbol')
      return
    }
    startTradingMutation.mutate({
      symbols: symbolsList,
      strategy_name: selectedStrategy
    })
  }

  const handleStopTrading = () => {
    if (window.confirm('Are you sure you want to stop the trading engine?')) {
      stopTradingMutation.mutate()
    }
  }

  const handleUpdateBalance = (e) => {
    e.preventDefault()
    const balance = parseFloat(newBalance)
    if (isNaN(balance) || balance < 0) {
      alert('Please enter a valid positive number')
      return
    }
    updateBalanceMutation.mutate(balance)
  }

  const handleResetAccount = () => {
    if (window.confirm('Are you sure you want to reset your paper trading account? This will reset your balance and clear all trading statistics.')) {
      resetAccountMutation.mutate(null)
    }
  }

  const isEngineRunning = statusData?.trading_engine?.running || false
  const activeSymbols = statusData?.trading_engine?.symbols || []
  const tradingMode = statusData?.trading_mode || 'paper'
  const activeConfigs = symbolConfigs?.filter(c => c.is_active) || []
  const isPaperMode = tradingMode === 'paper'

  // Format currency
  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Control Panel</h1>

      {/* Engine Status Banner */}
      <div className={`rounded-lg p-4 mb-6 ${isEngineRunning ? 'bg-green-50 border border-green-200' : 'bg-gray-50 border border-gray-200'}`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <div className={`w-3 h-3 rounded-full mr-3 ${isEngineRunning ? 'bg-green-500 animate-pulse' : 'bg-gray-400'}`}></div>
            <div>
              <h2 className={`text-lg font-semibold ${isEngineRunning ? 'text-green-800' : 'text-gray-700'}`}>
                Trading Engine: {isEngineRunning ? 'Running' : 'Stopped'}
              </h2>
              {isEngineRunning && activeSymbols.length > 0 && (
                <p className="text-sm text-green-600">
                  Monitoring: {activeSymbols.join(', ')}
                </p>
              )}
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${
              tradingMode === 'live'
                ? 'bg-red-100 text-red-800'
                : 'bg-blue-100 text-blue-800'
            }`}>
              {tradingMode === 'live' ? 'LIVE MODE' : 'PAPER MODE'}
            </span>
          </div>
        </div>
      </div>

      {/* Paper Trading Account - Only show in paper mode */}
      {isPaperMode && paperAccount && (
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Paper Trading Account</h2>
            <button
              onClick={handleResetAccount}
              disabled={resetAccountMutation.isPending}
              className="text-sm text-red-600 hover:text-red-800 font-medium"
            >
              {resetAccountMutation.isPending ? 'Resetting...' : 'Reset Account'}
            </button>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
            {/* Current Balance */}
            <div className="bg-gradient-to-br from-indigo-50 to-indigo-100 rounded-lg p-4">
              <div className="text-xs text-indigo-600 uppercase tracking-wide font-medium">Current Balance</div>
              <div className="text-2xl font-bold text-indigo-700 mt-1">
                {formatCurrency(paperAccount.current_balance)}
              </div>
            </div>

            {/* Initial Balance */}
            <div className="bg-gray-50 rounded-lg p-4">
              <div className="text-xs text-gray-500 uppercase tracking-wide">Initial Balance</div>
              <div className="text-lg font-semibold text-gray-700 mt-1">
                {formatCurrency(paperAccount.initial_balance)}
              </div>
            </div>

            {/* Total P&L */}
            <div className={`rounded-lg p-4 ${paperAccount.total_pnl >= 0 ? 'bg-green-50' : 'bg-red-50'}`}>
              <div className={`text-xs uppercase tracking-wide ${paperAccount.total_pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                Total P&L
              </div>
              <div className={`text-lg font-semibold mt-1 ${paperAccount.total_pnl >= 0 ? 'text-green-700' : 'text-red-700'}`}>
                {paperAccount.total_pnl >= 0 ? '+' : ''}{formatCurrency(paperAccount.total_pnl)}
              </div>
            </div>

            {/* Return % */}
            <div className={`rounded-lg p-4 ${paperAccount.total_return_pct >= 0 ? 'bg-green-50' : 'bg-red-50'}`}>
              <div className={`text-xs uppercase tracking-wide ${paperAccount.total_return_pct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                Total Return
              </div>
              <div className={`text-lg font-semibold mt-1 ${paperAccount.total_return_pct >= 0 ? 'text-green-700' : 'text-red-700'}`}>
                {paperAccount.total_return_pct >= 0 ? '+' : ''}{paperAccount.total_return_pct.toFixed(2)}%
              </div>
            </div>
          </div>

          {/* Trading Statistics */}
          <div className="grid grid-cols-3 gap-4 mb-4 pt-4 border-t border-gray-200">
            <div className="text-center">
              <div className="text-2xl font-bold text-gray-900">{paperAccount.total_trades}</div>
              <div className="text-xs text-gray-500 uppercase">Total Trades</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-green-600">{paperAccount.winning_trades}</div>
              <div className="text-xs text-gray-500 uppercase">Winning</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold text-red-600">{paperAccount.losing_trades}</div>
              <div className="text-xs text-gray-500 uppercase">Losing</div>
            </div>
          </div>

          {/* Edit Balance Section */}
          {showBalanceEdit ? (
            <form onSubmit={handleUpdateBalance} className="pt-4 border-t border-gray-200">
              <div className="flex items-center space-x-3">
                <div className="flex-1">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Set New Balance
                  </label>
                  <div className="relative">
                    <span className="absolute left-3 top-2 text-gray-500">$</span>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={newBalance}
                      onChange={(e) => setNewBalance(e.target.value)}
                      className="block w-full pl-7 pr-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                      placeholder="100000.00"
                      autoFocus
                    />
                  </div>
                </div>
                <div className="flex space-x-2 pt-6">
                  <button
                    type="submit"
                    disabled={updateBalanceMutation.isPending}
                    className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:bg-gray-400 text-sm"
                  >
                    {updateBalanceMutation.isPending ? 'Saving...' : 'Save'}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowBalanceEdit(false)
                      setNewBalance('')
                    }}
                    className="bg-gray-200 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-300 text-sm"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </form>
          ) : (
            <div className="pt-4 border-t border-gray-200">
              <button
                onClick={() => {
                  setNewBalance(paperAccount.current_balance.toString())
                  setShowBalanceEdit(true)
                }}
                className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
              >
                Edit Balance
              </button>
            </div>
          )}
        </div>
      )}

      {/* Engine Control */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Trading Engine Control</h2>

        <div className="space-y-4">
          <div className="bg-indigo-50 border border-indigo-200 rounded-md p-4 mb-4">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg className="h-5 w-5 text-indigo-400" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="ml-3 flex-1">
                <h3 className="text-sm font-medium text-indigo-800">
                  Strategy: VuManChu Cipher B Divergences
                </h3>
                <p className="mt-2 text-sm text-indigo-700">
                  Multi-indicator strategy combining WaveTrend, RSI, MFI, Stochastic RSI, and divergence detection.
                </p>
              </div>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Symbols to Trade
            </label>

            {/* Symbol Input */}
            <div className="flex gap-2 mb-3">
              <div className="flex-1">
                <input
                  type="text"
                  value={symbolInput}
                  onChange={(e) => {
                    setSymbolInput(e.target.value.toUpperCase())
                    setValidationError('')
                  }}
                  onKeyPress={handleSymbolInputKeyPress}
                  disabled={isEngineRunning || isValidating}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm disabled:bg-gray-100 disabled:cursor-not-allowed uppercase"
                  placeholder="Enter symbol and press Enter (e.g., AAPL, BRK.B)"
                  maxLength={10}
                />
                {isValidating && (
                  <p className="mt-1 text-xs text-blue-600 flex items-center">
                    <svg className="animate-spin h-3 w-3 mr-1" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Validating symbol...
                  </p>
                )}
                {validationError && !isValidating && (
                  <p className="mt-1 text-xs text-red-600">{validationError}</p>
                )}
              </div>
              <button
                onClick={handleAddSymbol}
                disabled={isEngineRunning || !symbolInput.trim() || isValidating}
                className="px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
              >
                {isValidating ? (
                  <svg className="animate-spin h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                ) : (
                  'Add'
                )}
              </button>
            </div>

            {/* Symbols Table */}
            {symbolsList.length > 0 ? (
              <div className="border border-gray-200 rounded-md overflow-hidden">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Symbol
                      </th>
                      <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Action
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {symbolsList.map((symbol, index) => (
                      <tr key={symbol} className="hover:bg-gray-50 transition-colors">
                        <td className="px-4 py-3 whitespace-nowrap">
                          <div className="flex items-center">
                            <span className="inline-flex items-center justify-center h-8 w-8 rounded-full bg-indigo-100 text-indigo-600 font-semibold text-xs mr-3">
                              {index + 1}
                            </span>
                            <span className="text-sm font-medium text-gray-900">{symbol}</span>
                          </div>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-right">
                          <button
                            onClick={() => handleRemoveSymbol(symbol)}
                            disabled={isEngineRunning}
                            className="inline-flex items-center justify-center h-7 w-7 rounded-full bg-red-50 text-red-600 hover:bg-red-100 transition-colors disabled:bg-gray-100 disabled:text-gray-400 disabled:cursor-not-allowed"
                            title="Remove symbol"
                          >
                            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="border-2 border-dashed border-gray-300 rounded-md p-6 text-center">
                <svg className="mx-auto h-10 w-10 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                </svg>
                <p className="mt-2 text-sm text-gray-500">No symbols added yet</p>
                <p className="text-xs text-gray-400">Enter a symbol above and press Enter to add</p>
              </div>
            )}

            {isEngineRunning && (
              <p className="mt-2 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded px-3 py-2">
                ⚠️ Stop the engine to modify symbols
              </p>
            )}
          </div>

          <div className="flex space-x-4">
            <button
              onClick={handleStartTrading}
              disabled={startTradingMutation.isPending || isEngineRunning}
              className="flex-1 bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {startTradingMutation.isPending ? 'Starting...' : isEngineRunning ? 'Engine Running' : 'Start Trading'}
            </button>
            <button
              onClick={handleStopTrading}
              disabled={stopTradingMutation.isPending || !isEngineRunning}
              className="flex-1 bg-red-600 text-white px-4 py-2 rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {stopTradingMutation.isPending ? 'Stopping...' : 'Stop Trading'}
            </button>
          </div>
        </div>
      </div>

      {/* Active Trading Configurations */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Active Trading Configurations</h2>
          <Link
            to="/symbols"
            className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
          >
            Manage Configurations →
          </Link>
        </div>

        {activeConfigs.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead>
                <tr>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Symbol</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Take Profit</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Stop Loss</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Max Position</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Scale-In</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {activeConfigs.map((config) => (
                  <tr key={config.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm font-medium text-gray-900">{config.symbol}</td>
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {config.take_profit_pct === 0 ? <span className="text-gray-400">-</span> : `${config.take_profit_pct}%`}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {config.stop_loss_pct === 0 ? <span className="text-gray-400">-</span> : `${config.stop_loss_pct}%`}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-600">{config.max_position_size_pct}%</td>
                    <td className="px-4 py-3 text-sm text-gray-600">{config.scale_in_aggression}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-8 bg-gray-50 rounded-lg">
            <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            <h3 className="mt-2 text-sm font-medium text-gray-900">No Custom Configurations</h3>
            <p className="mt-1 text-sm text-gray-500">
              All symbols are using global default settings.
            </p>
            <div className="mt-4">
              <Link
                to="/symbols"
                className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700"
              >
                Add Symbol Configuration
              </Link>
            </div>
          </div>
        )}

        <div className="mt-4 pt-4 border-t border-gray-200">
          <p className="text-xs text-gray-500">
            Symbols without custom configurations will use global defaults from{' '}
            <Link to="/symbols" className="text-indigo-600 hover:text-indigo-800">Trading Config</Link>.
          </p>
        </div>
      </div>

      {/* Quick Settings Reference */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Quick Settings</h2>
          <Link
            to="/settings"
            className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
          >
            All Settings →
          </Link>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide">Trading Mode</div>
            <div className={`text-lg font-semibold mt-1 ${tradingMode === 'live' ? 'text-red-600' : 'text-green-600'}`}>
              {tradingMode === 'live' ? 'LIVE' : 'PAPER'}
            </div>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide">Check Interval</div>
            <div className="text-lg font-semibold mt-1 text-gray-900">
              {Math.round((statusData?.check_interval_seconds || 300) / 60)} min
            </div>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide">Custom Configs</div>
            <div className="text-lg font-semibold mt-1 text-indigo-600">
              {statusData?.active_symbol_configs || 0}
            </div>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="text-xs text-gray-500 uppercase tracking-wide">Environment</div>
            <div className="text-lg font-semibold mt-1 text-gray-900 capitalize">
              {statusData?.environment || 'development'}
            </div>
          </div>
        </div>
      </div>

      {/* Emergency Actions */}
      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Emergency Actions</h2>
        <div className="bg-red-50 border-l-4 border-red-400 p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-red-400" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3 flex-1">
              <p className="text-sm text-red-700">
                Use this button only in emergency situations to close all open positions immediately.
              </p>
              <button
                onClick={() => alert('Close all positions functionality to be implemented')}
                className="mt-4 bg-red-600 text-white px-4 py-2 rounded-md hover:bg-red-700"
              >
                Close All Positions
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default ControlPanel
