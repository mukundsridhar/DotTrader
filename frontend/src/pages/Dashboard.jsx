import { useQuery } from '@tanstack/react-query'
import { positionsAPI, tradesAPI, statusAPI } from '../services/api'
import { formatDistance } from 'date-fns'

function Dashboard() {
  const { data: status } = useQuery({
    queryKey: ['status'],
    queryFn: () => statusAPI.getStatus().then(res => res.data),
    refetchInterval: 5000,
  })

  const { data: positions = [] } = useQuery({
    queryKey: ['positions'],
    queryFn: () => positionsAPI.getPositions().then(res => res.data),
    refetchInterval: 10000,
  })

  const { data: trades = [] } = useQuery({
    queryKey: ['trades'],
    queryFn: () => tradesAPI.getTrades({ limit: 10 }).then(res => res.data),
    refetchInterval: 30000,
  })

  const totalPnL = positions.reduce((sum, pos) => sum + (pos.unrealized_pnl || 0), 0)
  const totalValue = positions.reduce((sum, pos) => sum + (pos.current_price * pos.quantity * 100), 0)

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-100 mb-6">Dashboard</h1>

      {/* Status Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <div className="card overflow-hidden">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <div className={`rounded-md p-3 ${status?.trading_mode === 'paper' ? 'bg-warning/20 border border-warning/30' : 'bg-success/20 border border-success/30'}`}>
                  <svg className={`h-6 w-6 ${status?.trading_mode === 'paper' ? 'text-warning' : 'text-success'}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-400 truncate">Trading Mode</dt>
                  <dd className="text-lg font-medium text-gray-100">{status?.trading_mode?.toUpperCase() || 'N/A'}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <div className="bg-info/20 border border-info/30 rounded-md p-3">
                  <svg className="h-6 w-6 text-info" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-400 truncate">Total P&L</dt>
                  <dd className={`text-lg font-medium ${totalPnL >= 0 ? 'text-success' : 'text-danger'}`}>
                    ${totalPnL.toFixed(2)}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <div className="bg-primary/20 border border-primary/30 rounded-md p-3">
                  <svg className="h-6 w-6 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-400 truncate">Open Positions</dt>
                  <dd className="text-lg font-medium text-gray-100">{positions.length}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <div className="bg-primary-light/20 border border-primary-light/30 rounded-md p-3">
                  <svg className="h-6 w-6 text-primary-light" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z" />
                  </svg>
                </div>
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-400 truncate">Portfolio Value</dt>
                  <dd className="text-lg font-medium text-gray-100">${totalValue.toFixed(2)}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Positions Table */}
      <div className="table-container mb-8">
        <div className="px-4 py-5 sm:px-6 border-b border-dark-border">
          <h3 className="text-lg leading-6 font-medium text-gray-100">Open Positions</h3>
        </div>
        <div className="overflow-x-auto scrollbar-thin">
          <table className="table">
            <thead className="table-header">
              <tr>
                <th className="table-header-cell">Symbol</th>
                <th className="table-header-cell">Quantity</th>
                <th className="table-header-cell">Entry Price</th>
                <th className="table-header-cell">Current Price</th>
                <th className="table-header-cell">Unrealized P&L</th>
                <th className="table-header-cell">Strategy</th>
              </tr>
            </thead>
            <tbody className="table-body">
              {positions.length === 0 ? (
                <tr>
                  <td colSpan="6" className="px-6 py-4 text-center text-sm text-gray-400">
                    No open positions
                  </td>
                </tr>
              ) : (
                positions.map((position) => (
                  <tr key={position.id} className="table-row">
                    <td className="table-cell font-medium text-gray-100">{position.symbol}</td>
                    <td className="table-cell">{position.quantity}</td>
                    <td className="table-cell">${position.entry_price?.toFixed(2)}</td>
                    <td className="table-cell">${position.current_price?.toFixed(2)}</td>
                    <td className={`table-cell font-medium ${position.unrealized_pnl >= 0 ? 'text-success' : 'text-danger'}`}>
                      ${position.unrealized_pnl?.toFixed(2)}
                    </td>
                    <td className="table-cell">{position.strategy_name}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Trades */}
      <div className="table-container">
        <div className="px-4 py-5 sm:px-6 border-b border-dark-border">
          <h3 className="text-lg leading-6 font-medium text-gray-100">Recent Trades</h3>
        </div>
        <div className="overflow-x-auto scrollbar-thin">
          <table className="table">
            <thead className="table-header">
              <tr>
                <th className="table-header-cell">Time</th>
                <th className="table-header-cell">Symbol</th>
                <th className="table-header-cell">Action</th>
                <th className="table-header-cell">Quantity</th>
                <th className="table-header-cell">Price</th>
                <th className="table-header-cell">P&L</th>
              </tr>
            </thead>
            <tbody className="table-body">
              {trades.length === 0 ? (
                <tr>
                  <td colSpan="6" className="px-6 py-4 text-center text-sm text-gray-400">
                    No recent trades
                  </td>
                </tr>
              ) : (
                trades.map((trade) => (
                  <tr key={trade.id} className="table-row">
                    <td className="table-cell">
                      {trade.timestamp ? formatDistance(new Date(trade.timestamp), new Date(), { addSuffix: true }) : 'N/A'}
                    </td>
                    <td className="table-cell font-medium text-gray-100">{trade.symbol}</td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={trade.action === 'BUY' ? 'badge-success' : 'badge-danger'}>
                        {trade.action}
                      </span>
                    </td>
                    <td className="table-cell">{trade.quantity}</td>
                    <td className="table-cell">
                      ${(trade.entry_price || trade.exit_price)?.toFixed(2)}
                    </td>
                    <td className={`table-cell font-medium ${
                      trade.pnl >= 0 ? 'text-success' : 'text-danger'
                    }`}>
                      {trade.pnl ? `$${trade.pnl.toFixed(2)}` : '-'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export default Dashboard
