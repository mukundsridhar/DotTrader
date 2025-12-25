import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { tradingAPI, strategyAPI } from '../services/api'

function ControlPanel() {
  const [symbols, setSymbols] = useState('AAPL,MSFT,GOOGL')
  const [selectedStrategy, setSelectedStrategy] = useState('Simple_Moving_Average_Crossover')

  const { data: strategies = [] } = useQuery({
    queryKey: ['strategies'],
    queryFn: () => strategyAPI.getStrategies().then(res => res.data),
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
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Strategy
            </label>
            <select
              value={selectedStrategy}
              onChange={(e) => setSelectedStrategy(e.target.value)}
              className="mt-1 block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm rounded-md"
            >
              {strategies.map((strategy) => (
                <option key={strategy.id} value={strategy.name}>
                  {strategy.name} {strategy.active ? '(Active)' : ''}
                </option>
              ))}
              {strategies.length === 0 && (
                <option value="Simple_Moving_Average_Crossover">
                  Simple_Moving_Average_Crossover (Default)
                </option>
              )}
            </select>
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

      {/* Risk Management */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Risk Management</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Max Open Positions
            </label>
            <input
              type="number"
              defaultValue="5"
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Max Position Size (%)
            </label>
            <input
              type="number"
              defaultValue="10"
              step="0.1"
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Min Account Balance ($)
            </label>
            <input
              type="number"
              defaultValue="1000"
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Cooldown Period (minutes)
            </label>
            <input
              type="number"
              defaultValue="60"
              className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
            />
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

