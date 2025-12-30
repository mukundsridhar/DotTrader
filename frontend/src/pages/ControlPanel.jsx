import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { tradingAPI, strategyAPI, configAPI } from '../services/api'

function ControlPanel() {
  const [symbols, setSymbols] = useState('AAPL,MSFT,GOOGL')
  // Always use VuManChu Cipher B strategy
  const selectedStrategy = 'VuManChuCipher_B'

  // Fetch current config
  const { data: configData } = useQuery({
    queryKey: ['env-vars'],
    queryFn: () => configAPI.getEnvVars().then(res => res.data),
  })

  const startTradingMutation = useMutation({
    mutationFn: (data) => tradingAPI.startTrading(data),
    onSuccess: () => {
      alert('Trading engine started successfully!')
    },
    onError: (error) => {
      alert(`Error starting trading: ${error.response?.data?.detail || error.message}`)
    },
  })

  const stopTradingMutation = useMutation({
    mutationFn: () => tradingAPI.stopTrading(),
    onSuccess: () => {
      alert('Trading engine stopped successfully!')
    },
    onError: (error) => {
      alert(`Error stopping trading: ${error.response?.data?.detail || error.message}`)
    },
  })

  const handleStartTrading = () => {
    const symbolList = symbols.split(',').map(s => s.trim())
    startTradingMutation.mutate({
      symbols: symbolList,
      strategy_name: selectedStrategy
    })
  }

  const handleStopTrading = () => {
    if (window.confirm('Are you sure you want to stop the trading engine?')) {
      stopTradingMutation.mutate()
    }
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Control Panel</h1>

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
              Symbols (comma-separated)
            </label>
            <input
              type="text"
              value={symbols}
              onChange={(e) => setSymbols(e.target.value)}
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              placeholder="AAPL,MSFT,GOOGL"
            />
          </div>

          <div className="flex space-x-4">
            <button
              onClick={handleStartTrading}
              disabled={startTradingMutation.isPending}
              className="flex-1 bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {startTradingMutation.isPending ? 'Starting...' : 'Start Trading'}
            </button>
            <button
              onClick={handleStopTrading}
              disabled={stopTradingMutation.isPending}
              className="flex-1 bg-red-600 text-white px-4 py-2 rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {stopTradingMutation.isPending ? 'Stopping...' : 'Stop Trading'}
            </button>
          </div>
        </div>
      </div>

      {/* Current Settings */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold text-gray-900">Current Trading Settings</h2>
          <a
            href="/settings"
            className="text-sm text-indigo-600 hover:text-indigo-800"
          >
            Edit Settings →
          </a>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Risk Management Settings */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Risk Management</h3>
            <div>
              <div className="text-xs text-gray-500">Max Open Positions</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.MAX_POSITIONS || '5'}
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Max Position Size</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.MAX_POSITION_SIZE_PERCENT || '10'}%
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Cooldown Period</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.COOLDOWN_PERIOD_MINUTES || '60'} min
              </div>
            </div>
          </div>

          {/* Advanced Trading Features */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Advanced Features</h3>
            <div>
              <div className="text-xs text-gray-500">Scale-In Aggression</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.SCALE_IN_AGGRESSION || '25'}%
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Stop-Loss</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.STOP_LOSS_PCT === '0' || !configData?.variables?.STOP_LOSS_PCT
                  ? <span className="text-gray-400">Disabled</span>
                  : `${configData.variables.STOP_LOSS_PCT}%`
                }
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Take-Profit</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.TAKE_PROFIT_PCT === '0' || !configData?.variables?.TAKE_PROFIT_PCT
                  ? <span className="text-gray-400">Disabled</span>
                  : `${configData.variables.TAKE_PROFIT_PCT}%`
                }
              </div>
            </div>
          </div>

          {/* Trading Mode */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Mode & Options</h3>
            <div>
              <div className="text-xs text-gray-500">Trading Mode</div>
              <div className="text-lg font-medium">
                <span className={configData?.variables?.TRADING_MODE === 'live' ? 'text-red-600' : 'text-green-600'}>
                  {configData?.variables?.TRADING_MODE === 'live' ? '🔴 LIVE' : '📄 PAPER'}
                </span>
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Check Interval</div>
              <div className="text-lg font-medium text-gray-900">
                {configData?.variables?.CHECK_INTERVAL_SECONDS || '300'}s
              </div>
            </div>
            <div>
              <div className="text-xs text-gray-500">Options Expiry</div>
              <div className="text-lg font-medium text-gray-900">
                ~{Math.round((configData?.variables?.OPTIONS_EXPIRY_DAYS || 365) / 30)} months
              </div>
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

