import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { backtestAPI, strategyAPI } from '../services/api'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

function Backtesting() {
  // Set default dates to past dates (1 year ago to 1 month ago)
  const getDefaultDates = () => {
    const today = new Date()
    const oneMonthAgo = new Date(today)
    oneMonthAgo.setMonth(today.getMonth() - 1)
    const oneYearAgo = new Date(today)
    oneYearAgo.setFullYear(today.getFullYear() - 1)
    
    return {
      start: oneYearAgo.toISOString().split('T')[0],
      end: oneMonthAgo.toISOString().split('T')[0]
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
    scale_in_aggression: 100  // Scale-in aggression (20-100%, default 100% = most aggressive)
  })
  
  const [backtestResult, setBacktestResult] = useState(null)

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
        alert('Backtest completed but returned no results. This may happen if:\n' +
              '- No data available for the selected date range\n' +
              '- The strategy generated no trading signals\n' +
              '- There was an error during backtesting\n\n' +
              'Try a different date range or check the backend logs for details.')
        setBacktestResult(null)
        return
      }
      
      setBacktestResult(result)
      alert(`Backtest completed successfully!\n\n` +
            `Total Return: ${result.metrics.total_return?.toFixed(2)}%\n` +
            `Trades: ${result.metrics.total_trades}\n` +
            `Win Rate: ${result.metrics.win_rate?.toFixed(1)}%`)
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
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Backtesting</h1>

      {/* Backtest Form */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Run New Backtest</h2>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Symbol
              </label>
              <input
                type="text"
                name="symbol"
                value={formData.symbol}
                onChange={handleInputChange}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Strategy
              </label>
              <div className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 bg-gray-50 text-gray-700 sm:text-sm">
                VuManChu Cipher B Divergences
              </div>
              <p className="mt-1 text-xs text-gray-500">Strategy is fixed for this system</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Start Date
              </label>
              <input
                type="date"
                name="start_date"
                value={formData.start_date}
                onChange={handleInputChange}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                End Date
              </label>
              <input
                type="date"
                name="end_date"
                value={formData.end_date}
                onChange={handleInputChange}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Initial Balance ($)
              </label>
              <input
                type="number"
                name="initial_balance"
                value={formData.initial_balance}
                onChange={handleInputChange}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Timeframe
              </label>
              <select
                name="timeframe"
                value={formData.timeframe}
                onChange={handleInputChange}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              >
                <option value="1h">1 Hour</option>
                <option value="1d">1 Day</option>
                <option value="15m">15 Minutes</option>
                <option value="5m">5 Minutes</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Options DTE (Days)
              </label>
              <input
                type="number"
                name="options_dte"
                value={formData.options_dte}
                onChange={handleInputChange}
                min="1"
                max="730"
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
              <p className="mt-1 text-xs text-gray-500">
                Days to expiration for options (45 = ~1.5 months, 365 = 1 year LEAPS)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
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
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                required
              />
              <p className="mt-1 text-xs text-gray-500">
                Maximum percentage of account balance to use per position (10% = conservative, 25% = moderate, 50% = aggressive)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Scale In Aggression
              </label>
              <div className="flex items-center gap-4">
                <span className="text-xs text-gray-500 whitespace-nowrap">Least Aggressive (20%)</span>
                <input
                  type="range"
                  name="scale_in_aggression"
                  value={formData.scale_in_aggression}
                  onChange={handleInputChange}
                  min="20"
                  max="100"
                  step="5"
                  className="flex-1 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
                />
                <span className="text-xs text-gray-500 whitespace-nowrap">Most Aggressive (100%)</span>
              </div>
              <div className="mt-2 text-center">
                <span className="text-sm font-medium text-indigo-600">
                  {formData.scale_in_aggression}% - {formData.scale_in_aggression === 100 ? 'Full position in one buy' : `${formData.scale_in_aggression}% of max position per buy signal`}
                </span>
              </div>
              <p className="mt-1 text-xs text-gray-500">
                Controls how aggressively to scale into positions. 100% = enter full position on first buy signal. Lower values = accumulate position over multiple buy signals (e.g., 20% = buy 20% of max position each time).
              </p>
            </div>
          </div>

          <button
            type="submit"
            disabled={backtestMutation.isPending}
            className="w-full bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed flex items-center justify-center"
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
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 mb-6">
          <div className="flex items-center">
            <svg className="animate-spin h-8 w-8 text-blue-600 mr-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <div>
              <h3 className="text-lg font-medium text-blue-900">Running Backtest...</h3>
              <p className="text-sm text-blue-700 mt-1">
                Fetching historical data, calculating indicators, and simulating trades. This may take a minute.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* No Results Message */}
      {backtestMutation.isSuccess && !backtestResult && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 mb-6">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-yellow-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-yellow-800">No Results Generated</h3>
              <div className="mt-2 text-sm text-yellow-700">
                <p>The backtest completed but didn't generate any results. This could be because:</p>
                <ul className="list-disc list-inside mt-2 space-y-1">
                  <li>No historical data available for the selected date range</li>
                  <li>The strategy didn't generate any trading signals</li>
                  <li>An error occurred during processing (check backend logs)</li>
                </ul>
                <p className="mt-2 font-medium">Try adjusting your backtest parameters and run again.</p>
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
            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Total Return (Account)
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className={`text-2xl font-bold ${backtestResult.metrics.total_return >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {backtestResult.metrics.total_return?.toFixed(2)}%
              </p>
              <p className="text-xs text-gray-400 mt-1">
                ${backtestResult.metrics.total_return_dollars?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Percentage return based on your entire account balance (initial: ${backtestResult.metrics.initial_balance?.toLocaleString() || '0'}).
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Return on Capital
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className={`text-2xl font-bold ${backtestResult.metrics.capital_efficiency_return >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {backtestResult.metrics.capital_efficiency_return?.toFixed(2)}%
              </p>
              <p className="text-xs text-gray-400 mt-1">
                Max deployed: ${backtestResult.metrics.max_capital_deployed?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Return based on maximum capital actually deployed in positions. Shows capital efficiency - how well you used the money you risked.
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Win Rate
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {backtestResult.metrics.win_rate?.toFixed(1)}%
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Percentage of trades that resulted in profit. Higher is generally better, but doesn't tell the full story without profit factor.
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Total Trades
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {backtestResult.metrics.total_trades}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Total number of closed positions (SELL orders). More trades generally means more statistical significance.
              </div>
            </div>
          </div>

          {/* Additional Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Max Drawdown
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-red-600">
                {backtestResult.metrics.max_drawdown?.toFixed(2)}%
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Maximum peak-to-trough decline in account value during the backtest. Lower is better - shows worst-case scenario risk.
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Profit Factor
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-gray-900">
                {backtestResult.metrics.profit_factor?.toFixed(2) || 'N/A'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Ratio of gross profits to gross losses. A value above 1.0 means profitable strategy. Higher is better (e.g., 2.0 = $2 won for every $1 lost).
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Avg Win
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-green-600">
                ${backtestResult.metrics.avg_win?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Average profit per winning trade. Compare with average loss to understand risk-reward ratio of the strategy.
              </div>
            </div>

            <div className="bg-white shadow rounded-lg p-4 group relative">
              <p className="text-sm text-gray-500 flex items-center gap-1">
                Avg Loss
                <span className="text-xs text-gray-400 cursor-help">ⓘ</span>
              </p>
              <p className="text-2xl font-bold text-red-600">
                ${backtestResult.metrics.avg_loss?.toFixed(2) || '0.00'}
              </p>
              <div className="absolute bottom-full left-0 mb-2 hidden group-hover:block w-64 p-2 bg-gray-900 text-white text-xs rounded shadow-lg z-10">
                Average loss per losing trade. A strategy with low win rate can still be profitable if avg win is much larger than avg loss.
              </div>
            </div>
          </div>

          {/* Equity Curve */}
          {backtestResult.equity_curve && backtestResult.equity_curve.length > 0 && (
            <div className="bg-white shadow rounded-lg p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Equity Curve</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={backtestResult.equity_curve}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 12 }}
                    tickFormatter={(value) => {
                      try {
                        const date = new Date(value)
                        if (isNaN(date.getTime())) {
                          return ''
                        }
                        // For intraday timeframes (< 1 day), show date and time
                        // For daily and above, show just the date
                        const isIntraday = ['1h', '2h', '4h', '15m', '5m', '1m', '30m'].includes(formData.timeframe)
                        
                        if (isIntraday) {
                          // Show month, day, and time for intraday
                          return date.toLocaleString('en-US', { 
                            month: 'short', 
                            day: 'numeric',
                            hour: 'numeric',
                            minute: '2-digit',
                            hour12: true
                          })
                        } else {
                          // Show just month and day for daily and above
                          return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
                        }
                      } catch {
                        return ''
                      }
                    }}
                  />
                  <YAxis
                    tick={{ fontSize: 12 }}
                    tickFormatter={(value) => `$${(value/1000).toFixed(0)}k`}
                  />
                  <Tooltip
                    formatter={(value) => [`$${Number(value).toFixed(2)}`, 'Equity']}
                    labelFormatter={(label) => {
                      try {
                        const date = new Date(label)
                        if (isNaN(date.getTime())) {
                          return label
                        }
                        // For intraday timeframes, show full date and time in tooltip
                        const isIntraday = ['1h', '2h', '4h', '15m', '5m', '1m', '30m'].includes(formData.timeframe)
                        
                        if (isIntraday) {
                          return date.toLocaleString('en-US', { 
                            month: 'short', 
                            day: 'numeric', 
                            year: 'numeric',
                            hour: 'numeric',
                            minute: '2-digit',
                            hour12: true
                          })
                        } else {
                          return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                        }
                      } catch {
                        return label
                      }
                    }}
                  />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="equity"
                    stroke="#4f46e5"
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
            <div className="bg-white shadow rounded-lg overflow-hidden">
              <div className="px-4 py-5 sm:px-6 border-b border-gray-200">
                <h3 className="text-lg leading-6 font-medium text-gray-900">Trade Breakdown</h3>
                <p className="mt-1 text-sm text-gray-500">Detailed entry and exit information for each trade</p>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Position #</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Entry #</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Action</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Signal</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Stock Price</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Option</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Strike</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Expiry</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">DTE</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Option Price</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Contracts</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Cumulative</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Total</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">P&L</th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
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
                      const borderClass = isFirstEntry && idx > 0 ? 'border-t-4 border-gray-400' : ''

                      return (
                      <tr key={idx} className={`${trade.action === 'BUY' ? 'bg-blue-50' : 'bg-gray-50'} ${borderClass}`}>
                        <td className="px-4 py-3 whitespace-nowrap text-sm font-semibold text-gray-700">
                          {positionNum}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
                          {trade.action === 'BUY' ? (trade.entry_number || 1) : '-'}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          {(() => {
                            try {
                              const date = new Date(trade.date)
                              if (isNaN(date.getTime())) {
                                return trade.date
                              }
                              // For intraday timeframes, show date and time
                              const isIntraday = ['1h', '2h', '4h', '15m', '5m', '1m', '30m'].includes(formData.timeframe)
                              
                              if (isIntraday) {
                                return date.toLocaleString('en-US', { 
                                  month: 'short', 
                                  day: 'numeric', 
                                  year: 'numeric',
                                  hour: 'numeric',
                                  minute: '2-digit',
                                  hour12: true
                                })
                              } else {
                                return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
                              }
                            } catch {
                              return trade.date
                            }
                          })()}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <span className={`px-2 py-1 text-xs font-semibold rounded ${
                            trade.action === 'BUY' ? 'bg-blue-100 text-blue-800' : 'bg-green-100 text-green-800'
                          }`}>
                            {trade.action}
                          </span>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                          {trade.signal_type}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          ${trade.stock_price?.toFixed(2)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm">
                          <span className={`px-2 py-1 text-xs font-semibold rounded ${
                            trade.option_type === 'CALL' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                          }`}>
                            {trade.option_type}
                          </span>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          ${trade.strike_price}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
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
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                          {trade.days_to_expiry !== undefined ? `${trade.days_to_expiry}d` : '-'}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          ${trade.option_price?.toFixed(2)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-900">
                          {trade.quantity}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-700">
                          {trade.action === 'BUY' && trade.cumulative_contracts ? (
                            <span className="font-medium">
                              {trade.cumulative_contracts}
                              {trade.entry_number > 1 && (
                                <span className="ml-1 text-xs text-indigo-600">
                                  (avg: ${trade.avg_entry_price?.toFixed(2)})
                                </span>
                              )}
                            </span>
                          ) : (
                            <span className="text-gray-400">-</span>
                          )}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                          ${(trade.total_cost || trade.total_proceeds || 0).toFixed(2)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm font-semibold">
                          {trade.pnl !== undefined ? (
                            <div>
                              <div className={trade.pnl >= 0 ? 'text-green-600' : 'text-red-600'}>
                                ${trade.pnl.toFixed(2)}
                              </div>
                              <div className={`text-xs ${trade.pnl >= 0 ? 'text-green-500' : 'text-red-500'}`}>
                                ({trade.pnl_pct?.toFixed(1)}%)
                              </div>
                              {trade.num_entries && trade.num_entries > 1 && (
                                <div className="text-xs text-gray-500 mt-1">
                                  {trade.num_entries} entries
                                </div>
                              )}
                            </div>
                          ) : (
                            <span className="text-gray-400">-</span>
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
      <div className="bg-white shadow rounded-lg mt-6">
        <div className="px-4 py-5 sm:px-6 border-b border-gray-200">
          <h3 className="text-lg leading-6 font-medium text-gray-900">Past Backtest Results</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Symbol</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Strategy</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Return</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Trades</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Win Rate</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {pastResults.map((result) => (
                <tr key={result.id}>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {new Date(result.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {result.symbol}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {result.strategy_name}
                  </td>
                  <td className={`px-6 py-4 whitespace-nowrap text-sm font-medium ${
                    result.metrics?.total_return >= 0 ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {result.metrics?.total_return?.toFixed(2)}%
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {result.metrics?.total_trades}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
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

