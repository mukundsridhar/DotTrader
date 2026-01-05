import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { symbolConfigAPI, configAPI } from '../services/api'

function SymbolConfigurations() {
  const queryClient = useQueryClient()
  const [isAddingNew, setIsAddingNew] = useState(false)
  const [editingSymbol, setEditingSymbol] = useState(null)
  const [editingGlobals, setEditingGlobals] = useState(false)
  const [formData, setFormData] = useState({
    symbol: '',
    timeframe: '1h',
    scale_in_aggression: 25,
    stop_loss_pct: 0,
    take_profit_pct: 0,
    max_position_size_pct: 10,
    options_expiry_days: 365,
    min_open_interest: 100,
    max_bid_ask_spread_percent: 5.0,
    is_active: true
  })
  const [globalFormData, setGlobalFormData] = useState({
    DEFAULT_TIMEFRAME: '1h',
    SCALE_IN_AGGRESSION: '25',
    STOP_LOSS_PCT: '0',
    TAKE_PROFIT_PCT: '0',
    MAX_POSITION_SIZE_PERCENT: '10',
    OPTIONS_EXPIRY_DAYS: '365',
    MIN_OPEN_INTEREST: '100',
    MAX_BID_ASK_SPREAD_PERCENT: '5.0'
  })

  // Fetch all symbol configs
  const { data: symbolConfigs, isLoading: configsLoading } = useQuery({
    queryKey: ['symbol-configs'],
    queryFn: () => symbolConfigAPI.getAllConfigs().then(res => res.data),
  })

  // Fetch global settings for reference
  const { data: globalSettings } = useQuery({
    queryKey: ['env-vars'],
    queryFn: () => configAPI.getEnvVars().then(res => res.data),
  })

  const createMutation = useMutation({
    mutationFn: (data) => symbolConfigAPI.createConfig(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['symbol-configs'])
      setIsAddingNew(false)
      resetForm()
      alert('Symbol configuration created successfully!')
    },
    onError: (error) => {
      alert(`Error creating configuration: ${error.response?.data?.detail || error.message}`)
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ symbol, data }) => symbolConfigAPI.updateConfig(symbol, data),
    onSuccess: () => {
      queryClient.invalidateQueries(['symbol-configs'])
      setEditingSymbol(null)
      resetForm()
      alert('Symbol configuration updated successfully!')
    },
    onError: (error) => {
      alert(`Error updating configuration: ${error.response?.data?.detail || error.message}`)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (symbol) => symbolConfigAPI.deleteConfig(symbol),
    onSuccess: () => {
      queryClient.invalidateQueries(['symbol-configs'])
      alert('Symbol configuration deleted. Will use global settings.')
    },
    onError: (error) => {
      alert(`Error deleting configuration: ${error.response?.data?.detail || error.message}`)
    },
  })

  const updateGlobalsMutation = useMutation({
    mutationFn: (variables) => configAPI.updateMultipleEnvVars(variables),
    onSuccess: () => {
      queryClient.invalidateQueries(['env-vars'])
      setEditingGlobals(false)
      alert('Global defaults updated successfully! Restart backend for changes to take effect.')
    },
    onError: (error) => {
      alert(`Error updating global settings: ${error.response?.data?.detail || error.message}`)
    },
  })

  const resetForm = () => {
    setFormData({
      symbol: '',
      timeframe: '1h',
      scale_in_aggression: 25,
      stop_loss_pct: 0,
      take_profit_pct: 0,
      max_position_size_pct: 10,
      options_expiry_days: 365,
      min_open_interest: 100,
      max_bid_ask_spread_percent: 5.0,
      is_active: true
    })
  }

  const handleEdit = (config) => {
    setFormData({
      symbol: config.symbol,
      timeframe: config.timeframe || '1h',
      scale_in_aggression: config.scale_in_aggression,
      stop_loss_pct: config.stop_loss_pct,
      take_profit_pct: config.take_profit_pct,
      max_position_size_pct: config.max_position_size_pct,
      options_expiry_days: config.options_expiry_days,
      min_open_interest: config.min_open_interest,
      max_bid_ask_spread_percent: config.max_bid_ask_spread_percent,
      is_active: config.is_active
    })
    setEditingSymbol(config.symbol)
    setIsAddingNew(true)
  }

  const handleDelete = (symbol) => {
    if (window.confirm(`Are you sure you want to delete configuration for ${symbol}? It will revert to global settings.`)) {
      deleteMutation.mutate(symbol)
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault()

    if (editingSymbol) {
      // Update existing
      const { symbol, ...updateData } = formData
      updateMutation.mutate({ symbol: editingSymbol, data: updateData })
    } else {
      // Create new
      createMutation.mutate(formData)
    }
  }

  const handleCancel = () => {
    setIsAddingNew(false)
    setEditingSymbol(null)
    setEditingGlobals(false)
    resetForm()
  }

  const handleEditGlobals = () => {
    // Populate form with current global settings
    if (globalSettings?.variables) {
      setGlobalFormData({
        DEFAULT_TIMEFRAME: globalSettings.variables.DEFAULT_TIMEFRAME || '1h',
        SCALE_IN_AGGRESSION: globalSettings.variables.SCALE_IN_AGGRESSION || '25',
        STOP_LOSS_PCT: globalSettings.variables.STOP_LOSS_PCT || '0',
        TAKE_PROFIT_PCT: globalSettings.variables.TAKE_PROFIT_PCT || '0',
        MAX_POSITION_SIZE_PERCENT: globalSettings.variables.MAX_POSITION_SIZE_PERCENT || '10',
        OPTIONS_EXPIRY_DAYS: globalSettings.variables.OPTIONS_EXPIRY_DAYS || '365',
        MIN_OPEN_INTEREST: globalSettings.variables.MIN_OPEN_INTEREST || '100',
        MAX_BID_ASK_SPREAD_PERCENT: globalSettings.variables.MAX_BID_ASK_SPREAD_PERCENT || '5.0'
      })
    }
    setEditingGlobals(true)
  }

  const handleSubmitGlobals = (e) => {
    e.preventDefault()
    updateGlobalsMutation.mutate(globalFormData)
  }

  if (configsLoading) {
    return <div className="px-4 py-6 sm:px-0">Loading configurations...</div>
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Trading Configuration</h1>
          <p className="mt-2 text-sm text-gray-600">
            Configure trading parameters and options settings globally or per-ticker. For any tickers that do not have a custom trading parameter set, global options trading settings will be used.
          </p>
        </div>
        {!isAddingNew && !editingGlobals && (
          <div className="flex space-x-3">
            <button
              onClick={handleEditGlobals}
              className="bg-gray-600 text-white px-4 py-2 rounded-md hover:bg-gray-700"
            >
              Edit Global Defaults
            </button>
            <button
              onClick={() => setIsAddingNew(true)}
              className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700"
            >
              + Add Symbol
            </button>
          </div>
        )}
      </div>

      {/* Global Settings Reference */}
      <div className="bg-white border border-gray-200 rounded-lg shadow-sm p-6 mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Global Default Settings</h3>

        <div className="space-y-6">
          {/* Trading Parameters */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-3 pb-2 border-b border-gray-200">Trading Parameters</h4>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Timeframe</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.DEFAULT_TIMEFRAME || '1h'}
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Scale-In Aggression</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.SCALE_IN_AGGRESSION || '25'}%
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Stop-Loss</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.STOP_LOSS_PCT === '0' || !globalSettings?.variables?.STOP_LOSS_PCT
                    ? <span className="text-gray-400">Disabled</span>
                    : `${globalSettings?.variables?.STOP_LOSS_PCT}%`}
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Take-Profit</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.TAKE_PROFIT_PCT === '0' || !globalSettings?.variables?.TAKE_PROFIT_PCT
                    ? <span className="text-gray-400">Disabled</span>
                    : `${globalSettings?.variables?.TAKE_PROFIT_PCT}%`}
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Max Position Size</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.MAX_POSITION_SIZE_PERCENT || '10'}%
                </div>
              </div>
            </div>
          </div>

          {/* Options Settings */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-3 pb-2 border-b border-gray-200">Options Settings</h4>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Options Expiry Days</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.OPTIONS_EXPIRY_DAYS || '365'}
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Min Open Interest</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.MIN_OPEN_INTEREST || '100'}
                </div>
              </div>
              <div className="bg-gray-100 rounded-md p-3">
                <div className="text-xs text-gray-600 mb-1">Max Bid-Ask Spread</div>
                <div className="text-lg font-semibold text-indigo-600">
                  {globalSettings?.variables?.MAX_BID_ASK_SPREAD_PERCENT || '5.0'}%
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Edit Global Defaults Form */}
      {editingGlobals && (
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Edit Global Default Settings
          </h2>
          <p className="text-sm text-gray-600 mb-4">
            These settings apply to all symbols that don't have custom configurations.
          </p>
          <form onSubmit={handleSubmitGlobals} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Timeframe
                </label>
                <select
                  value={globalFormData.DEFAULT_TIMEFRAME}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, DEFAULT_TIMEFRAME: e.target.value }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                >
                  <option value="1h">1 Hour</option>
                  <option value="4h">4 Hours</option>
                  <option value="1d">1 Day</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Max Position Size (%)
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="1"
                  max="100"
                  value={globalFormData.MAX_POSITION_SIZE_PERCENT}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, MAX_POSITION_SIZE_PERCENT: e.target.value }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Scale-In Aggression: {globalFormData.SCALE_IN_AGGRESSION}%
                </label>
                <input
                  type="range"
                  min="5"
                  max="100"
                  step="5"
                  value={globalFormData.SCALE_IN_AGGRESSION}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, SCALE_IN_AGGRESSION: e.target.value }))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Stop-Loss (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  value={globalFormData.STOP_LOSS_PCT}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, STOP_LOSS_PCT: e.target.value }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Take-Profit (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="500"
                  value={globalFormData.TAKE_PROFIT_PCT}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, TAKE_PROFIT_PCT: e.target.value }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>
            </div>

            <div className="border-t border-gray-200 pt-4 mt-4">
              <h3 className="text-md font-semibold text-gray-900 mb-3">Options Settings</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Options Expiry Days
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1825"
                    value={globalFormData.OPTIONS_EXPIRY_DAYS}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, OPTIONS_EXPIRY_DAYS: e.target.value }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Min Open Interest
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100000"
                    value={globalFormData.MIN_OPEN_INTEREST}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, MIN_OPEN_INTEREST: e.target.value }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Max Bid-Ask Spread (%)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="50"
                    value={globalFormData.MAX_BID_ASK_SPREAD_PERCENT}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, MAX_BID_ASK_SPREAD_PERCENT: e.target.value }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>
              </div>
            </div>

            <div className="flex space-x-4 pt-4">
              <button
                type="submit"
                disabled={updateGlobalsMutation.isPending}
                className="bg-indigo-600 text-white px-6 py-2 rounded-md hover:bg-indigo-700 disabled:bg-gray-400"
              >
                Save Global Defaults
              </button>
              <button
                type="button"
                onClick={handleCancel}
                className="bg-gray-300 text-gray-700 px-6 py-2 rounded-md hover:bg-gray-400"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Add/Edit Symbol Form */}
      {isAddingNew && (
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            {editingSymbol ? `Edit ${editingSymbol}` : 'Add New Symbol Configuration'}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Symbol
                </label>
                <input
                  type="text"
                  value={formData.symbol}
                  onChange={(e) => setFormData(prev => ({ ...prev, symbol: e.target.value.toUpperCase() }))}
                  disabled={!!editingSymbol}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm uppercase disabled:bg-gray-100"
                  placeholder="AAPL"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Timeframe
                </label>
                <select
                  value={formData.timeframe}
                  onChange={(e) => setFormData(prev => ({ ...prev, timeframe: e.target.value }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                >
                  <option value="1h">1 Hour</option>
                  <option value="4h">4 Hours</option>
                  <option value="1d">1 Day</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Max Position Size (%)
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="1"
                  max="100"
                  value={formData.max_position_size_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, max_position_size_pct: parseFloat(e.target.value) }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Scale-In Aggression: {formData.scale_in_aggression}%
                </label>
                <input
                  type="range"
                  min="5"
                  max="100"
                  step="5"
                  value={formData.scale_in_aggression}
                  onChange={(e) => setFormData(prev => ({ ...prev, scale_in_aggression: parseFloat(e.target.value) }))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Stop-Loss (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  value={formData.stop_loss_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, stop_loss_pct: parseFloat(e.target.value) }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Take-Profit (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="500"
                  value={formData.take_profit_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, take_profit_pct: parseFloat(e.target.value) }))}
                  className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  required
                />
              </div>
            </div>

            <div className="border-t border-gray-200 pt-4 mt-4">
              <h3 className="text-md font-semibold text-gray-900 mb-3">Options Settings</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Options Expiry Days
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1825"
                    value={formData.options_expiry_days}
                    onChange={(e) => setFormData(prev => ({ ...prev, options_expiry_days: parseInt(e.target.value) }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Min Open Interest
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100000"
                    value={formData.min_open_interest}
                    onChange={(e) => setFormData(prev => ({ ...prev, min_open_interest: parseInt(e.target.value) }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Max Bid-Ask Spread (%)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="50"
                    value={formData.max_bid_ask_spread_percent}
                    onChange={(e) => setFormData(prev => ({ ...prev, max_bid_ask_spread_percent: parseFloat(e.target.value) }))}
                    className="block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    required
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center pt-6">
              <input
                type="checkbox"
                checked={formData.is_active}
                onChange={(e) => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
                className="h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded"
              />
              <label className="ml-2 block text-sm text-gray-900">
                Active (enable trading for this symbol)
              </label>
            </div>

            <div className="flex space-x-4 pt-4">
              <button
                type="submit"
                disabled={createMutation.isPending || updateMutation.isPending}
                className="bg-indigo-600 text-white px-6 py-2 rounded-md hover:bg-indigo-700 disabled:bg-gray-400"
              >
                {editingSymbol ? 'Update' : 'Create'}
              </button>
              <button
                type="button"
                onClick={handleCancel}
                className="bg-gray-300 text-gray-700 px-6 py-2 rounded-md hover:bg-gray-400"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Configurations Table */}
      <div className="bg-white shadow rounded-lg overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Symbol
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Timeframe
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Scale-In
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Stop-Loss
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Take-Profit
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Max Position
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {symbolConfigs && symbolConfigs.length > 0 ? (
              symbolConfigs.map((config) => (
                <tr key={config.id}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {config.symbol}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {config.timeframe || '1h'}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {config.scale_in_aggression}%
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {config.stop_loss_pct === 0 ? (
                      <span className="text-gray-400">Disabled</span>
                    ) : (
                      `${config.stop_loss_pct}%`
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {config.take_profit_pct === 0 ? (
                      <span className="text-gray-400">Disabled</span>
                    ) : (
                      `${config.take_profit_pct}%`
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {config.max_position_size_pct}%
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {config.is_active ? (
                      <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">
                        Active
                      </span>
                    ) : (
                      <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800">
                        Inactive
                      </span>
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <button
                      onClick={() => handleEdit(config)}
                      className="text-indigo-600 hover:text-indigo-900 mr-4"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => handleDelete(config.symbol)}
                      className="text-red-600 hover:text-red-900"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan="8" className="px-6 py-8 text-center text-sm text-gray-500">
                  No symbol-specific configurations. All symbols use global settings.
                  <br />
                  <button
                    onClick={() => setIsAddingNew(true)}
                    className="mt-2 text-indigo-600 hover:text-indigo-800"
                  >
                    Add your first symbol configuration →
                  </button>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default SymbolConfigurations
