import { useQuery } from '@tanstack/react-query'
import { tradesAPI, signalsAPI } from '../services/api'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'

const COLORS = ['#8b5cf6', '#10b981', '#ef4444', '#f59e0b', '#3b82f6']

function Analytics() {
  const { data: trades = [] } = useQuery({
    queryKey: ['all-trades'],
    queryFn: () => tradesAPI.getTrades({ limit: 1000 }).then(res => res.data),
  })

  const { data: signals = [] } = useQuery({
    queryKey: ['all-signals'],
    queryFn: () => signalsAPI.getSignals({ limit: 500 }).then(res => res.data),
  })

  // Calculate analytics
  const closedTrades = trades.filter(t => t.action === 'SELL')
  const totalPnL = closedTrades.reduce((sum, t) => sum + (t.pnl || 0), 0)
  const winningTrades = closedTrades.filter(t => t.pnl > 0)
  const losingTrades = closedTrades.filter(t => t.pnl < 0)
  const winRate = closedTrades.length > 0 ? (winningTrades.length / closedTrades.length) * 100 : 0

  // P&L by symbol
  const pnlBySymbol = {}
  closedTrades.forEach(trade => {
    if (!pnlBySymbol[trade.symbol]) {
      pnlBySymbol[trade.symbol] = 0
    }
    pnlBySymbol[trade.symbol] += trade.pnl || 0
  })
  
  const symbolData = Object.entries(pnlBySymbol).map(([symbol, pnl]) => ({
    symbol,
    pnl
  }))

  // Signal distribution
  const signalCounts = signals.reduce((acc, signal) => {
    acc[signal.signal_type] = (acc[signal.signal_type] || 0) + 1
    return acc
  }, {})

  const signalData = Object.entries(signalCounts).map(([type, count]) => ({
    name: type,
    value: count
  }))

  // Trade win/loss distribution
  const tradeDistribution = [
    { name: 'Winning', value: winningTrades.length },
    { name: 'Losing', value: losingTrades.length }
  ]

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-100 mb-6">Analytics</h1>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="card shadow rounded-lg p-4">
          <p className="text-sm text-gray-400">Total P&L</p>
          <p className={`text-2xl font-bold ${totalPnL >= 0 ? 'text-success' : 'text-danger'}`}>
            ${totalPnL.toFixed(2)}
          </p>
        </div>
        <div className="card shadow rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Trades</p>
          <p className="text-2xl font-bold text-gray-100">
            {closedTrades.length}
          </p>
        </div>
        <div className="card shadow rounded-lg p-4">
          <p className="text-sm text-gray-400">Win Rate</p>
          <p className="text-2xl font-bold text-primary">
            {winRate.toFixed(1)}%
          </p>
        </div>
        <div className="card shadow rounded-lg p-4">
          <p className="text-sm text-gray-400">Avg Win / Loss</p>
          <p className="text-2xl font-bold text-gray-100">
            ${winningTrades.length > 0 ? (winningTrades.reduce((s, t) => s + t.pnl, 0) / winningTrades.length).toFixed(2) : 0} /
            ${losingTrades.length > 0 ? (losingTrades.reduce((s, t) => s + Math.abs(t.pnl), 0) / losingTrades.length).toFixed(2) : 0}
          </p>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* P&L by Symbol */}
        <div className="card shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">P&L by Symbol</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={symbolData}>
              <CartesianGrid stroke="#475569" strokeDasharray="3 3" />
              <XAxis dataKey="symbol" stroke="#94a3b8" tick={{ fill: '#9ca3af' }} />
              <YAxis stroke="#94a3b8" tick={{ fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #475569', borderRadius: '0.375rem' }} labelStyle={{ color: '#f3f4f6' }} itemStyle={{ color: '#e5e7eb' }} />
              <Legend />
              <Bar dataKey="pnl" fill="#8b5cf6" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Win/Loss Distribution */}
        <div className="card shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">Trade Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={tradeDistribution}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {tradeDistribution.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={index === 0 ? '#10b981' : '#ef4444'} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #475569', borderRadius: '0.375rem' }} labelStyle={{ color: '#f3f4f6' }} itemStyle={{ color: '#e5e7eb' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Signal Distribution */}
        <div className="card shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">Signal Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={signalData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {signalData.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #475569', borderRadius: '0.375rem' }} labelStyle={{ color: '#f3f4f6' }} itemStyle={{ color: '#e5e7eb' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Trade Timeline */}
        <div className="card shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">Recent Performance</h3>
          <div className="space-y-2">
            {closedTrades.slice(0, 10).map((trade, idx) => (
              <div key={idx} className="flex justify-between items-center py-2 border-b border-dark-border">
                <div>
                  <span className="font-medium text-gray-100">{trade.symbol}</span>
                  <span className="text-sm text-gray-400 ml-2">
                    {new Date(trade.timestamp).toLocaleDateString()}
                  </span>
                </div>
                <span className={`font-medium ${trade.pnl >= 0 ? 'text-success' : 'text-danger'}`}>
                  ${trade.pnl?.toFixed(2)}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Detailed Trade Table */}
      <div className="card shadow rounded-lg">
        <div className="px-4 py-5 sm:px-6 border-b border-dark-border">
          <h3 className="text-lg leading-6 font-medium text-gray-100">All Trades</h3>
        </div>
        <div className="overflow-x-auto scrollbar-thin">
          <table className="min-w-full divide-y divide-dark-border table">
            <thead className="bg-dark-elevated table-header">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Symbol</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Action</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Quantity</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Price</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">P&L</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider table-header-cell">Strategy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-border table-body">
              {trades.map((trade) => (
                <tr key={trade.id} className="table-row">
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400 table-cell">
                    {new Date(trade.timestamp).toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-100 table-cell">
                    {trade.symbol}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap table-cell">
                    <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                      trade.action === 'BUY' ? 'badge-success' : 'badge-danger'
                    }`}>
                      {trade.action}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400 table-cell">
                    {trade.quantity}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400 table-cell">
                    ${(trade.entry_price || trade.exit_price)?.toFixed(2)}
                  </td>
                  <td className={`px-6 py-4 whitespace-nowrap text-sm font-medium table-cell ${
                    trade.pnl >= 0 ? 'text-success' : 'text-danger'
                  }`}>
                    {trade.pnl ? `$${trade.pnl.toFixed(2)}` : '-'}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-400 table-cell">
                    {trade.strategy_name}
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

export default Analytics


