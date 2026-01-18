import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { backtestAPI, strategyAPI } from '../services/api'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

function Backtesting() {
  // Set default dates: Jan 1, 2025 to current date
  const getDefaultDates = () => {
    const today = new Date()
    const startOfYear = new Date(2025, 0, 1)  // January 1, 2025

    return {
      start: startOfYear.toISOString().split('T')[0],
      end: today.toISOString().split('T')[0]
    }
  }
  
  const defaultDates = getDefaultDates()
  
  const [formData, setFormData] = useState({
    symbol: 'AAPL',
    strategy_name: 'VuManChuCipher_B',
    start_date: defaultDates.start,
    end_date: defaultDates.end,
    initial_balance: 100000,
    timeframe: '1d',
    options_dte: 365,  // Days to expiration for options (default 1 year)
    position_size_pct: 10,  // Max percentage of balance to use per position (default 10%)
    scale_in_aggression: 25,  // Scale-in aggression (5-100%, default 25%)
    stop_loss_pct: 0,  // Stop-loss percentage (0 = disabled)
    take_profit_pct: 0  // Take-profit percentage (0 = disabled)
  })
  
  const [backtestResult, setBacktestResult] = useState(null)
  const [showAdvancedOptions, setShowAdvancedOptions] = useState(false)

  const { data: pastResults = [] } = useQuery({
    queryKey: ['backtest-results'],
    queryFn: () => backtestAPI.getResults({ limit: 10 }).then(res => res.data),
  })

  const backtestMutation = useMutation({
    mutationFn: (data) => backtestAPI.runBacktest(data),
    onSuccess: (response) => {
      const result = response.data

      // Check if result has data
      if (!result || !result.metrics || Object.keys(result.metrics).length === 0) {
        setBacktestResult(null)
        return
      }

      setBacktestResult(result)
    },
    onError: (error) => {
      alert(`Error running backtest: ${error.response?.data?.detail || error.message}`)
      setBacktestResult(null)
    },
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    
    // Validate dates
    const startDate = new Date(formData.start_date)
    const endDate = new Date(formData.end_date)
    const today = new Date()
    today.setHours(23, 59, 59, 999) // End of today
    
    if (startDate > today) {
      alert(`Error: Start date cannot be in the future. Today is ${today.toLocaleDateString()}.`)
      return
    }
    
    if (endDate > today) {
      alert(`Error: End date cannot be in the future. Today is ${today.toLocaleDateString()}.`)
      return
    }
    
    if (endDate <= startDate) {
      alert('Error: End date must be after start date.')
      return
    }
    
    backtestMutation.mutate(formData)
  }

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-100 mb-6">Backtesting</h1>

      {/* Backtest Form */}
      <div className="card shadow rounded-lg p-6 mb-6">
        <h2 className="text-xl font-semibold text-gray-100 mb-4">Run New Backtest</h2>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Symbol
              </label>
              <input
                type="text"
                name="symbol"
                value={formData.symbol}
                onChange={handleInputChange}
                className="input mt-1 block w-full"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Strategy
              </label>
              <div className="input mt-1 block w-full bg-dark-elevated text-gray-300">
                VuManChu Cipher B Divergences
              </div>
              <p className="mt-1 text-xs text-gray-400">Strategy is fixed for this system</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Start Date
              </label>
              <input
                type="date"
                name="start_date"
                value={formData.start_date}
                onChange={handleInputChange}
                className="input mt-1 block w-full"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                End Date
              </label>
              <input
                type="date"
                name="end_date"
                value={formData.end_date}
                onChange={handleInputChange}
                className="input mt-1 block w-full"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Initial Balance ($)
              </label>
              <input
                type="number"
                name="initial_balance"
                value={formData.initial_balance}
                onChange={handleInputChange}
                className="input mt-1 block w-full"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Timeframe
              </label>
              <select
                name="timeframe"
                value={formData.timeframe}
                onChange={handleInputChange}
                className="select mt-1 block w-full"
              >
                <option value="1h">1 Hour</option>
                <option value="4h">4 Hours</option>
                <option value="1d">Daily</option>
                <option value="1wk">Weekly</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Options DTE (Days)
              </label>
              <input
                type="number"
                name="options_dte"
                value={formData.options_dte}
                onChange={handleInputChange}
                min="1"
                max="730"
                className="input mt-1 block w-full"
                required
              />
              <p className="mt-1 text-xs text-gray-400">
                Days to expiration for options (45 = ~1.5 months, 365 = 1 year LEAPS)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Max Position Size (%)
              </label>
              <input
                type="number"
                name="position_size_pct"
                value={formData.position_size_pct}
                onChange={handleInputChange}
                min="1"
                max="100"
                step="0.1"
                className="input mt-1 block w-full"
                required
              />
              <p className="mt-1 text-xs text-gray-400">
                Maximum percentage of account balance to use per position (10% = conservative, 25% = moderate, 50% = aggressive)
              </p>
            </div>

          </div>

          {/* Advanced Options Collapsible */}
          <div className="mt-4 border border-dark-border rounded-lg">
            <button
              type="button"
              onClick={() => setShowAdvancedOptions(!showAdvancedOptions)}
              className="w-full flex items-center justify-between px-4 py-3 bg-dark-elevated hover:bg-dark-elevated/80 rounded-lg transition-colors"
            >
              <span className="text-sm font-medium text-gray-300">Advanced Options</span>
              <svg
                className={`w-5 h-5 text-gray-400 transition-transform ${showAdvancedOptions ? 'rotate-180' : ''}`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>

            {showAdvancedOptions && (
              <div className="p-4 border-t border-dark-border grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Scale In Aggression
                  </label>
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-gray-400 whitespace-nowrap">Least (5%)</span>
                    <input
                      type="range"
                      name="scale_in_aggression"
                      value={formData.scale_in_aggression}
                      onChange={handleInputChange}
                      min="5"
                      max="100"
                      step="5"
                      className="flex-1 h-2 bg-dark-elevated rounded-lg appearance-none cursor-pointer accent-primary"
                    />
                    <span className="text-xs text-gray-400 whitespace-nowrap">Most (100%)</span>
                  </div>
                  <div className="mt-2 text-center">
                    <span className="text-sm font-medium text-primary">
                      {formData.scale_in_aggression}% - {formData.scale_in_aggression === 100 ? 'Full position in one buy' : `${formData.scale_in_aggression}% of max position per buy signal`}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-400">
                    Controls how aggressively to scale into positions. 100% = enter full position on first buy signal.
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Stop-Loss (%)
                  </label>
                  <input
                    type="number"
                    name="stop_loss_pct"
                    value={formData.stop_loss_pct}
                    onChange={handleInputChange}
                    min="0"
                    max="100"
                    step="5"
                    className="input mt-1 block w-full"
                  />
                  <p className="mt-1 text-xs text-gray-400">
                    Exit if loss exceeds this %. 0 = disabled.
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Take-Profit (%)
                  </label>
                  <input
                    type="number"
                    name="take_profit_pct"
                    value={formData.take_profit_pct}
                    onChange={handleInputChange}
                    min="0"
                    max="500"
                    step="10"
                    className="input mt-1 block w-full"
                  />
                  <p className="mt-1 text-xs text-gray-400">
                    Exit when profit reaches this %. When set, VMC sell signals are ignored. 0 = use VMC signals.
                  </p>
                </div>
              </div>
            )}
          </div>

          <button
            type="submit"
            disabled={backtestMutation.isPending}
            className="btn-primary mt-4 w-full flex items-center justify-center"
          >
            {backtestMutation.isPending && (
              <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
            )}
            {backtestMutation.isPending ? 'Running Backtest...' : 'Run Backtest'}
          </button>
        </form>
      </div>

      {/* Loading State */}
      {backtestMutation.isPending && (
        <div className="badge-info rounded-lg p-6 mb-6 border border-dark-border">
          <div className="flex items-center">
            <svg className="animate-spin h-8 w-8 text-primary mr-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <div>
              <h3 className="text-lg font-medium text-gray-100">Running Backtest...</h3>
              <p className="text-sm text-gray-400 mt-1">
                Fetching historical data, calculating indicators, and simulating trades. This may take a minute.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Success Message */}
      {backtestResult && backtestResult.metrics && (
        <div className="badge-success rounded-lg p-6 mb-6 border-2 border-success">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-6 w-6 text-success" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3 flex-1">
              <h3 className="text-base font-bold text-gray-100">
                ✓ Backtest Completed Successfully!
              </h3>
              <div className="mt-2 text-sm text-gray-300">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <p className="font-semibold">Total Return:</p>
                    <p className={`text-lg font-bold ${backtestResult.metrics.total_return >= 0 ? 'text-success' : 'text-danger'}`}>
                      {backtestResult.metrics.total_return?.toFixed(2)}%
                      <span className="text-sm ml-1">
                        (${backtestResult.metrics.total_return_dollars?.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) || '0.00'})
                      </span>
                    </p>
                  </div>
                  <div>
                    <p className="font-semibold">Total Trades:</p>
                    <p className="text-lg font-bold text-gray-100">
                      {backtestResult.metrics.total_trades}
                    </p>
                  </div>
                  <div>
                    <p className="font-semibold">Win Rate:</p>
                    <p className="text-lg font-bold text-gray-100">
                      {backtestResult.metrics.win_rate?.toFixed(1)}%
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Insufficient Capital Warning */}
      {backtestResult && backtestResult.warnings && backtestResult.warnings.skipped_buys_count > 0 && (
        <div className="badge-warning rounded-lg p-6 mb-6 border-2 border-warning">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-6 w-6 text-warning" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3 flex-1">
              <h3 className="text-base font-bold text-gray-100">
                ⚠️ Insufficient Capital: {backtestResult.warnings.skipped_buys_count} Buy Signal{backtestResult.warnings.skipped_buys_count > 1 ? 's' : ''} Skipped
              </h3>
              <div className="mt-2 text-sm text-gray-300">
                <p className="font-semibold">
                  The strategy generated {backtestResult.warnings.skipped_buys_count} buy signal{backtestResult.warnings.skipped_buys_count > 1 ? 's' : ''}, but there wasn't enough capital to execute {backtestResult.warnings.skipped_buys_count > 1 ? 'them' : 'it'}.
                </p>

                {backtestResult.warnings.skipped_buys_sample && backtestResult.warnings.skipped_buys_sample.length > 0 && (
                  <div className="mt-3 p-3 bg-dark-elevated rounded border border-dark-border">
                    <p className="font-semibold mb-2 text-gray-300">Example from skipped signals:</p>
                    {backtestResult.warnings.skipped_buys_sample.map((skip, idx) => (
                      <div key={idx} className="mb-2 text-xs text-gray-400">
                        <p>• Stock Price: <span className="font-mono">${skip.stock_price?.toFixed(2)}</span></p>
                        <p>• Option Premium: <span className="font-mono">${skip.option_price?.toFixed(2)}/share</span></p>
                        <p>• Required for 1 contract: <span className="font-mono font-semibold text-warning">${skip.required_for_one_contract?.toFixed(2)}</span></p>
                        <p>• Available capital for this buy: <span className="font-mono">${skip.this_buy_value?.toFixed(2)}</span></p>
                        <p>• Max allowed position size: <span className="font-mono">${skip.max_position_value?.toFixed(2)}</span></p>
                      </div>
                    ))}
                  </div>
                )}

                <div className="mt-4">
                  <p className="font-semibold mb-2 text-gray-300">Solutions:</p>
                  <ul className="list-disc list-inside space-y-1 ml-2 text-gray-400">
                    <li><strong>Increase account size:</strong> More capital allows purchasing expensive option contracts</li>
                    <li>
                      <strong>Adjust max position size:</strong> Currently {formData.position_size_pct}%
                      {formData.position_size_pct < 15
                        ? ' - try increasing to 15-25% for better flexibility'
                        : ' - consider adjusting based on your risk tolerance'}
                    </li>
                    <li>
                      <strong>Reduce options DTE:</strong> Currently {formData.options_dte} days
                      {formData.options_dte > 180
                        ? ' - try shorter DTE (45-90 days) for cheaper premiums'
                        : ' - shorter DTE options have lower premiums'}
                    </li>
                    <li><strong>Use a higher timeframe:</strong> Fewer signals means larger position sizes per trade</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Estimated Pricing Warning */}
      {backtestResult && backtestResult.pricing_info && backtestResult.pricing_info.used_estimated_pricing && (
        <div className="badge-warning rounded-lg p-6 mb-6 border-2 border-warning/50 bg-warning/10">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-6 w-6 text-warning" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3 flex-1">
              <h3 className="text-base font-bold text-gray-100">
                Estimated Options Pricing Used
              </h3>
              <div className="mt-2 text-sm text-gray-300">
                <p>
                  <strong className="text-warning">{backtestResult.pricing_info.estimated_trades}</strong> trade price calculation{backtestResult.pricing_info.estimated_trades !== 1 ? 's' : ''} used
                  Black-Scholes model estimates instead of real market data.
                  {backtestResult.pricing_info.alpaca_trades > 0 && (
                    <span> ({backtestResult.pricing_info.alpaca_trades} used real Alpaca market prices)</span>
                  )}
                </p>
                <p className="mt-2 text-gray-400">
                  Alpaca historical options data is only available from <strong>February 2024</strong> onwards.
                  Estimated prices may differ from actual market prices.
                </p>
                {backtestResult.pricing_info.sample_estimated_dates && backtestResult.pricing_info.sample_estimated_dates.length > 0 && (
                  <p className="mt-2 text-xs text-gray-500">
                    Sample dates with estimated pricing: {backtestResult.pricing_info.sample_estimated_dates.join(', ')}
                  </p>
                )}
                <p className="mt-3 text-xs text-gray-400">
                  To use real market prices, configure your Alpaca API credentials in Settings and backtest dates from Feb 2024 onwards.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* No Results Message */}
      {backtestMutation.isSuccess && !backtestResult && (
        <div className="badge-warning rounded-lg p-6 mb-6 border border-dark-border">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-warning" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-gray-100">No Results Generated</h3>
              <div className="mt-2 text-sm text-gray-400">
                <p>The backtest completed but didn't generate any results. This could be because:</p>
                <ul className="list-disc list-inside mt-2 space-y-1">
                  <li>No historical data available for the selected date range</li>
                  <li>The strategy didn't generate any trading signals</li>
                  <li>An error occurred during processing (check backend logs)</li>
                </ul>
                <p className="mt-2 font-medium text-gray-300">Try adjusting your backtest parameters and run again.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Results */}
      {backtestResult && backtestResult.metrics && (
        <div className="space-y-6">
          {/* Metrics Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Total Return (Account)
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className={`text-2xl font-bold ${backtestResult.metrics.total_return >= 0 ? 'text-success' : 'text-danger'}`}>
                {backtestResult.metrics.total_return?.toFixed(2)}%
                <span className="text-base ml-2">
                  (${backtestResult.metrics.total_return_dollars?.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) || '0.00'})
                </span>
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Percentage return based on your entire account balance (initial: ${backtestResult.metrics.initial_balance?.toLocaleString() || '0'}).
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Return on Capital
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className={`text-2xl font-bold ${backtestResult.metrics.capital_efficiency_return >= 0 ? 'text-success' : 'text-danger'}`}>
                {backtestResult.metrics.capital_efficiency_return?.toFixed(2)}%
              </p>
              <p className="text-sm text-gray-500 mt-1">
                Max: ${backtestResult.metrics.max_capital_deployed?.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Return based on maximum capital actually deployed in positions. Shows capital efficiency - how well you used the money you risked.
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Win Rate
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-100">
                {backtestResult.metrics.win_rate?.toFixed(1)}%
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Percentage of trades that resulted in profit. Higher is generally better, but doesn't tell the full story without profit factor.
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Total Trades
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-100">
                {backtestResult.metrics.total_trades}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Total number of closed positions (SELL orders). More trades generally means more statistical significance.
              </div>
            </div>
          </div>

          {/* Additional Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Max Drawdown
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-danger">
                {backtestResult.metrics.max_drawdown?.toFixed(2)}%
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Maximum peak-to-trough decline in account value during the backtest. Lower is better - shows worst-case scenario risk.
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Profit Factor
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-100">
                {backtestResult.metrics.profit_factor?.toFixed(2) || 'N/A'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Ratio of gross profits to gross losses. A value above 1.0 means profitable strategy. Higher is better (e.g., 2.0 = $2 won for every $1 lost).
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Avg Win
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-success">
                ${backtestResult.metrics.avg_win?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Average profit per winning trade. Compare with average loss to understand risk-reward ratio of the strategy.
              </div>
            </div>

            <div className="card shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-400 flex items-center gap-1">
                Avg Loss
                <span className="text-xs text-gray-500 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-danger">
                ${backtestResult.metrics.avg_loss?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-dark-surface text-gray-100 text-xs rounded shadow-lg z-10 border border-dark-border">
                Average loss per losing trade. A strategy with low win rate can still be profitable if avg win is much larger than avg loss.
              </div>
            </div>
          </div>

          {/* Equity Curve */}
          {backtestResult.equity_curve && backtestResult.equity_curve.length > 0 && (
            <div className="card shadow rounded-lg p-6">
              <h3 className="text-lg font-semibold text-gray-100 mb-4">Equity Curve</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={backtestResult.equity_curve}>
                  <CartesianGrid stroke="#475569" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 12, fill: '#9ca3af' }}
                    tickFormatter={(value) => {
                      try {
                        const date = new Date(value)
                        if (isNaN(date.getTime())) {
                          return ''
                        }
                        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
                      } catch {
                        return ''
                      }
                    }}
                  />
                  <YAxis
                    tick={{ fontSize: 12, fill: '#9ca3af' }}
                    tickFormatter={(value) => `$${(value/1000).toFixed(0)}k`}
                  />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #475569', borderRadius: '0.375rem' }}
                    labelStyle={{ color: '#f3f4f6' }}
                    itemStyle={{ color: '#e5e7eb' }}
                    formatter={(value) => [`$${Number(value).toFixed(2)}`, 'Equity']}
                    labelFormatter={(label) => {
                      try {
                        const date = new Date(label)
                        if (isNaN(date.getTime())) {
                          return label
                        }
                        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                      } catch {
                        return label
                      }
                    }}
                  />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="equity"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    dot={backtestResult.equity_curve.length < 100}
                    name="Portfolio Value"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Detailed Trade Breakdown */}
          {backtestResult.trades && backtestResult.trades.length > 0 && (
            <div className="card shadow rounded-lg overflow-hidden">
              <div className="px-4 py-5 sm:px-6 border-b border-dark-border">
                <h3 className="text-lg leading-6 font-medium text-gray-100">Trade Breakdown</h3>
                <p className="mt-1 text-sm text-gray-400">Detailed entry and exit information for each trade</p>
              </div>
              <div className="overflow-x-auto scrollbar-thin">
                <table className="table-container min-w-full">
                  <thead className="table-header">
                    <tr>
                      <th className="table-header-cell">Position #</th>
                      <th className="table-header-cell">Entry #</th>
                      <th className="table-header-cell">Date</th>
                      <th className="table-header-cell">Action</th>
                      <th className="table-header-cell">Signal</th>
                      <th className="table-header-cell">Stock Price</th>
                      <th className="table-header-cell">Option</th>
                      <th className="table-header-cell">Strike</th>
                      <th className="table-header-cell">Expiry</th>
                      <th className="table-header-cell">DTE</th>
                      <th className="table-header-cell">Option Price</th>
                      <th className="table-header-cell">Contracts</th>
                      <th className="table-header-cell">Cumulative</th>
                      <th className="table-header-cell">Total</th>
                      <th className="table-header-cell">P&L</th>
                      <th className="table-header-cell">Price Source</th>
                    </tr>
                  </thead>
                  <tbody className="table-body divide-y divide-dark-border">
                    {backtestResult.trades.map((trade, idx) => {
                      // Calculate position number - increment on each SELL
                      let positionNum = 1
                      for (let i = 0; i <= idx; i++) {
                        if (backtestResult.trades[i].action === 'SELL') {
                          positionNum++
                        }
                      }
                      // If current trade is SELL, decrement to get the position it's closing
                      if (trade.action === 'SELL') positionNum--

                      // Determine if this is first entry of a new position (show border)
                      const isFirstEntry = idx === 0 || backtestResult.trades[idx - 1].action === 'SELL'
                      const borderClass = isFirstEntry && idx > 0 ? 'border-t-4 border-dark-border' : ''

                      return (
                      <tr key={idx} className={`table-row ${trade.action === 'BUY' ? 'bg-dark-elevated' : 'bg-dark-surface'} ${borderClass}`}>
                        <td className="table-cell font-semibold">
                          {positionNum}
                        </td>
                        <td className="table-cell">
                          {trade.action === 'BUY' ? (trade.entry_number || 1) : '-'}
                        </td>
                        <td className="table-cell">
                          {(() => {
                            try {
                              const date = new Date(trade.date)
                              if (isNaN(date.getTime())) {
                                return trade.date
                              }
                              return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                            } catch {
                              return trade.date
                            }
                          })()}
                        </td>
                        <td className="table-cell">
                          <span className={`px-2 py-1 text-xs font-semibold rounded ${
                            trade.action === 'BUY' ? 'badge-info' : 'badge-success'
                          }`}>
                            {trade.action}
                          </span>
                        </td>
                        <td className="table-cell text-gray-400">
                          {trade.signal_type}
                        </td>
                        <td className="table-cell">
                          ${trade.stock_price?.toFixed(2)}
                        </td>
                        <td className="table-cell">
                          <span className={`px-2 py-1 text-xs font-semibold rounded ${
                            trade.option_type === 'CALL' ? 'badge-success' : 'badge-danger'
                          }`}>
                            {trade.option_type}
                          </span>
                        </td>
                        <td className="table-cell">
                          ${trade.strike_price}
                        </td>
                        <td className="table-cell text-gray-400">
                          {trade.expiry_date ? (() => {
                            try {
                              const date = new Date(trade.expiry_date)
                              if (isNaN(date.getTime())) return trade.expiry_date
                              return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                            } catch {
                              return trade.expiry_date
                            }
                          })() : '-'}
                        </td>
                        <td className="table-cell text-gray-400">
                          {trade.days_to_expiry !== undefined ? `${trade.days_to_expiry}d` : '-'}
                        </td>
                        <td className="table-cell">
                          ${trade.option_price?.toFixed(2)}
                        </td>
                        <td className="table-cell">
                          {trade.quantity}
                        </td>
                        <td className="table-cell">
                          {trade.action === 'BUY' && trade.cumulative_contracts ? (
                            <span className="font-medium">
                              {trade.cumulative_contracts}
                              {trade.entry_number > 1 && (
                                <span className="ml-1 text-xs text-primary">
                                  (avg: ${trade.avg_entry_price?.toFixed(2)})
                                </span>
                              )}
                            </span>
                          ) : (
                            <span className="text-gray-500">-</span>
                          )}
                        </td>
                        <td className="table-cell font-medium">
                          ${(trade.total_cost || trade.total_proceeds || 0).toFixed(2)}
                        </td>
                        <td className="table-cell font-semibold">
                          {trade.pnl !== undefined ? (
                            <div>
                              <div className={trade.pnl >= 0 ? 'text-success' : 'text-danger'}>
                                ${trade.pnl.toFixed(2)}
                              </div>
                              <div className={`text-xs ${trade.pnl >= 0 ? 'text-success' : 'text-danger'}`}>
                                ({trade.pnl_pct?.toFixed(1)}%)
                              </div>
                              {trade.num_entries && trade.num_entries > 1 && (
                                <div className="text-xs text-gray-400 mt-1">
                                  {trade.num_entries} entries
                                </div>
                              )}
                            </div>
                          ) : (
                            <span className="text-gray-500">-</span>
                          )}
                        </td>
                        <td className="table-cell">
                          {trade.pricing_source ? (
                            <span className={`px-2 py-1 text-xs font-semibold rounded ${
                              trade.pricing_source === 'alpaca' ? 'bg-success/20 text-success' : 'bg-warning/20 text-warning'
                            }`}>
                              {trade.pricing_source === 'alpaca' ? 'Market' : 'Est.'}
                            </span>
                          ) : (
                            <span className="text-gray-500">-</span>
                          )}
                        </td>
                      </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Past Results */}
      <div className="card shadow rounded-lg mt-6">
        <div className="px-4 py-5 sm:px-6 border-b border-dark-border">
          <h3 className="text-lg leading-6 font-medium text-gray-100">Past Backtest Results</h3>
        </div>
        <div className="overflow-x-auto scrollbar-thin">
          <table className="table-container min-w-full">
            <thead className="table-header">
              <tr>
                <th className="table-header-cell">Date</th>
                <th className="table-header-cell">Symbol</th>
                <th className="table-header-cell">Strategy</th>
                <th className="table-header-cell">Return</th>
                <th className="table-header-cell">Trades</th>
                <th className="table-header-cell">Win Rate</th>
              </tr>
            </thead>
            <tbody className="table-body divide-y divide-dark-border">
              {pastResults.map((result) => (
                <tr key={result.id} className="table-row">
                  <td className="table-cell text-gray-400">
                    {new Date(result.created_at).toLocaleDateString()}
                  </td>
                  <td className="table-cell font-medium text-gray-100">
                    {result.symbol}
                  </td>
                  <td className="table-cell text-gray-400">
                    {result.strategy_name}
                  </td>
                  <td className={`table-cell font-medium ${
                    result.metrics?.total_return >= 0 ? 'text-success' : 'text-danger'
                  }`}>
                    {result.metrics?.total_return?.toFixed(2)}%
                  </td>
                  <td className="table-cell text-gray-400">
                    {result.metrics?.total_trades}
                  </td>
                  <td className="table-cell text-gray-400">
                    {result.metrics?.win_rate?.toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export default Backtesting

