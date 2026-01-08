import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { symbolConfigAPI, globalConfigAPI } from '../services/api'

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
    default_timeframe: '1h',
    scale_in_aggression: 25,
    stop_loss_pct: 0,
    take_profit_pct: 0,
    max_position_size_percent: 10,
    options_expiry_days: 365,
    min_open_interest: 100,
    max_bid_ask_spread_percent: 5.0
  })

  // Fetch all symbol configs
  const { data: symbolConfigs, isLoading: configsLoading } = useQuery({
    queryKey: ['symbol-configs'],
    queryFn: () => symbolConfigAPI.getAllConfigs().then(res => res.data),
  })

  // Fetch global settings for reference
  const { data: globalSettings } = useQuery({
    queryKey: ['global-config'],
    queryFn: () => globalConfigAPI.getConfig().then(res => res.data),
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
    mutationFn: (data) => globalConfigAPI.updateConfig(data),
    onSuccess: () => {
      queryClient.invalidateQueries(['global-config'])
      setEditingGlobals(false)
      alert('Global defaults updated successfully! Changes take effect immediately.')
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
    if (globalSettings) {
      setGlobalFormData({
        default_timeframe: globalSettings.default_timeframe || '1h',
        scale_in_aggression: globalSettings.scale_in_aggression || 25,
        stop_loss_pct: globalSettings.stop_loss_pct || 0,
        take_profit_pct: globalSettings.take_profit_pct || 0,
        max_position_size_percent: globalSettings.max_position_size_percent || 10,
        options_expiry_days: globalSettings.options_expiry_days || 365,
        min_open_interest: globalSettings.min_open_interest || 100,
        max_bid_ask_spread_percent: globalSettings.max_bid_ask_spread_percent || 5.0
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
          <h1 className="text-3xl font-bold text-gray-100">Trading Configuration</h1>
          <p className="mt-2 text-sm text-gray-400">
            Configure trading parameters and options settings globally or per-ticker. For any tickers that do not have a custom trading parameter set, global options trading settings will be used.
          </p>
        </div>
        {!isAddingNew && !editingGlobals && (
          <div className="flex space-x-3">
            <button
              onClick={handleEditGlobals}
              className="btn-secondary"
            >
              Edit Global Defaults
            </button>
            <button
              onClick={() => setIsAddingNew(true)}
              className="btn-primary"
            >
              + Add Symbol
            </button>
          </div>
        )}
      </div>

      {/* Global Settings Reference */}
      <div className="card border border-dark-border rounded-lg shadow-sm p-6 mb-6">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">Global Default Settings</h3>

        <div className="space-y-6">
          {/* Trading Parameters */}
          <div>
            <h4 className="text-sm font-medium text-gray-300 mb-3 pb-2 border-b border-dark-border">Trading Parameters</h4>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Timeframe</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.default_timeframe || '1h'}
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Scale-In Aggression</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.scale_in_aggression || 25}%
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Stop-Loss</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.stop_loss_pct === 0 || !globalSettings?.stop_loss_pct
                    ? <span className="text-gray-500">Disabled</span>
                    : `${globalSettings?.stop_loss_pct}%`}
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Take-Profit</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.take_profit_pct === 0 || !globalSettings?.take_profit_pct
                    ? <span className="text-gray-500">Disabled</span>
                    : `${globalSettings?.take_profit_pct}%`}
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Max Position Size</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.max_position_size_percent || 10}%
                </div>
              </div>
            </div>
          </div>

          {/* Options Settings */}
          <div>
            <h4 className="text-sm font-medium text-gray-300 mb-3 pb-2 border-b border-dark-border">Options Settings</h4>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Options Expiry Days</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.options_expiry_days || 365}
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Min Open Interest</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.min_open_interest || 100}
                </div>
              </div>
              <div className="bg-dark-elevated rounded-md p-3">
                <div className="text-xs text-gray-400 mb-1">Max Bid-Ask Spread</div>
                <div className="text-lg font-semibold text-primary">
                  {globalSettings?.max_bid_ask_spread_percent || 5.0}%
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Edit Global Defaults Form */}
      {editingGlobals && (
        <div className="card shadow rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-100 mb-4">
            Edit Global Default Settings
          </h2>
          <p className="text-sm text-gray-400 mb-4">
            These settings apply to all symbols that don't have custom configurations.
          </p>
          <form onSubmit={handleSubmitGlobals} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Timeframe
                </label>
                <select
                  value={globalFormData.default_timeframe}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, default_timeframe: e.target.value }))}
                  className="select"
                  required
                >
                  <option value="1h">1 Hour</option>
                  <option value="4h">4 Hours</option>
                  <option value="1d">1 Day</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Max Position Size (%)
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="1"
                  max="100"
                  value={globalFormData.max_position_size_percent}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, max_position_size_percent: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Scale-In Aggression: {globalFormData.scale_in_aggression}%
                </label>
                <input
                  type="range"
                  min="5"
                  max="100"
                  step="5"
                  value={globalFormData.scale_in_aggression}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, scale_in_aggression: parseFloat(e.target.value) }))}
                  className="w-full h-2 bg-dark-elevated rounded-lg appearance-none cursor-pointer"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Stop-Loss (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  value={globalFormData.stop_loss_pct}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, stop_loss_pct: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Take-Profit (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="500"
                  value={globalFormData.take_profit_pct}
                  onChange={(e) => setGlobalFormData(prev => ({ ...prev, take_profit_pct: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>
            </div>

            <div className="border-t border-dark-border pt-4 mt-4">
              <h3 className="text-md font-semibold text-gray-100 mb-3">Options Settings</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Options Expiry Days
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1825"
                    value={globalFormData.options_expiry_days}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, options_expiry_days: parseInt(e.target.value) }))}
                    className="input"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Min Open Interest
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100000"
                    value={globalFormData.min_open_interest}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, min_open_interest: parseInt(e.target.value) }))}
                    className="input"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Max Bid-Ask Spread (%)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="50"
                    value={globalFormData.max_bid_ask_spread_percent}
                    onChange={(e) => setGlobalFormData(prev => ({ ...prev, max_bid_ask_spread_percent: parseFloat(e.target.value) }))}
                    className="input"
                    required
                  />
                </div>
              </div>
            </div>

            <div className="flex space-x-4 pt-4">
              <button
                type="submit"
                disabled={updateGlobalsMutation.isPending}
                className="btn-primary disabled:opacity-50"
              >
                Save Global Defaults
              </button>
              <button
                type="button"
                onClick={handleCancel}
                className="btn-secondary"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Add/Edit Symbol Form */}
      {isAddingNew && (
        <div className="card shadow rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-100 mb-4">
            {editingSymbol ? `Edit ${editingSymbol}` : 'Add New Symbol Configuration'}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Symbol
                </label>
                <input
                  type="text"
                  value={formData.symbol}
                  onChange={(e) => setFormData(prev => ({ ...prev, symbol: e.target.value.toUpperCase() }))}
                  disabled={!!editingSymbol}
                  className="input uppercase disabled:opacity-50"
                  placeholder="AAPL"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Timeframe
                </label>
                <select
                  value={formData.timeframe}
                  onChange={(e) => setFormData(prev => ({ ...prev, timeframe: e.target.value }))}
                  className="select"
                  required
                >
                  <option value="1h">1 Hour</option>
                  <option value="4h">4 Hours</option>
                  <option value="1d">1 Day</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Max Position Size (%)
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="1"
                  max="100"
                  value={formData.max_position_size_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, max_position_size_pct: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Scale-In Aggression: {formData.scale_in_aggression}%
                </label>
                <input
                  type="range"
                  min="5"
                  max="100"
                  step="5"
                  value={formData.scale_in_aggression}
                  onChange={(e) => setFormData(prev => ({ ...prev, scale_in_aggression: parseFloat(e.target.value) }))}
                  className="w-full h-2 bg-dark-elevated rounded-lg appearance-none cursor-pointer"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Stop-Loss (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  value={formData.stop_loss_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, stop_loss_pct: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Take-Profit (%) - 0 = Disabled
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="500"
                  value={formData.take_profit_pct}
                  onChange={(e) => setFormData(prev => ({ ...prev, take_profit_pct: parseFloat(e.target.value) }))}
                  className="input"
                  required
                />
              </div>
            </div>

            <div className="border-t border-dark-border pt-4 mt-4">
              <h3 className="text-md font-semibold text-gray-100 mb-3">Options Settings</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Options Expiry Days
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1825"
                    value={formData.options_expiry_days}
                    onChange={(e) => setFormData(prev => ({ ...prev, options_expiry_days: parseInt(e.target.value) }))}
                    className="input"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Min Open Interest
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100000"
                    value={formData.min_open_interest}
                    onChange={(e) => setFormData(prev => ({ ...prev, min_open_interest: parseInt(e.target.value) }))}
                    className="input"
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Max Bid-Ask Spread (%)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="50"
                    value={formData.max_bid_ask_spread_percent}
                    onChange={(e) => setFormData(prev => ({ ...prev, max_bid_ask_spread_percent: parseFloat(e.target.value) }))}
                    className="input"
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
                className="h-4 w-4 text-primary focus:ring-primary border-dark-border rounded"
              />
              <label className="ml-2 block text-sm text-gray-100">
                Active (enable trading for this symbol)
              </label>
            </div>

            <div className="flex space-x-4 pt-4">
              <button
                type="submit"
                disabled={createMutation.isPending || updateMutation.isPending}
                className="btn-primary disabled:opacity-50"
              >
                {editingSymbol ? 'Update' : 'Create'}
              </button>
              <button
                type="button"
                onClick={handleCancel}
                className="btn-secondary"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Configurations Table */}
      <div className="table-container shadow rounded-lg overflow-hidden scrollbar-thin">
        <table className="table">
          <thead className="table-header">
            <tr>
              <th className="table-header-cell">
                Symbol
              </th>
              <th className="table-header-cell">
                Timeframe
              </th>
              <th className="table-header-cell">
                Scale-In
              </th>
              <th className="table-header-cell">
                Stop-Loss
              </th>
              <th className="table-header-cell">
                Take-Profit
              </th>
              <th className="table-header-cell">
                Max Position
              </th>
              <th className="table-header-cell">
                Status
              </th>
              <th className="table-header-cell text-right">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="table-body divide-y divide-dark-border">
            {symbolConfigs && symbolConfigs.length > 0 ? (
              symbolConfigs.map((config) => (
                <tr key={config.id} className="table-row">
                  <td className="table-cell font-medium">
                    {config.symbol}
                  </td>
                  <td className="table-cell">
                    {config.timeframe || '1h'}
                  </td>
                  <td className="table-cell">
                    {config.scale_in_aggression}%
                  </td>
                  <td className="table-cell">
                    {config.stop_loss_pct === 0 ? (
                      <span className="text-gray-500">Disabled</span>
                    ) : (
                      `${config.stop_loss_pct}%`
                    )}
                  </td>
                  <td className="table-cell">
                    {config.take_profit_pct === 0 ? (
                      <span className="text-gray-500">Disabled</span>
                    ) : (
                      `${config.take_profit_pct}%`
                    )}
                  </td>
                  <td className="table-cell">
                    {config.max_position_size_pct}%
                  </td>
                  <td className="table-cell">
                    {config.is_active ? (
                      <span className="badge-success">
                        Active
                      </span>
                    ) : (
                      <span className="badge-neutral">
                        Inactive
                      </span>
                    )}
                  </td>
                  <td className="table-cell text-right font-medium">
                    <button
                      onClick={() => handleEdit(config)}
                      className="text-primary hover:text-indigo-400 mr-4"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => handleDelete(config.symbol)}
                      className="text-danger hover:text-red-400"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan="8" className="px-6 py-8 text-center text-sm text-gray-400">
                  No symbol-specific configurations. All symbols use global settings.
                  <br />
                  <button
                    onClick={() => setIsAddingNew(true)}
                    className="mt-2 text-primary hover:text-indigo-400"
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
