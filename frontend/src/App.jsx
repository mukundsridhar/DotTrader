import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import ControlPanel from './pages/ControlPanel'
import SymbolConfigurations from './pages/SymbolConfigurations'
import Backtesting from './pages/Backtesting'
import Analytics from './pages/Analytics'
import Settings from './pages/Settings'

function App() {
  // Function to determine active link styling
  const getLinkClass = ({ isActive }) => {
    return isActive
      ? "border-primary text-gray-100 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium transition-colors duration-200"
      : "border-transparent text-gray-400 hover:border-dark-hover hover:text-gray-200 inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium transition-colors duration-200"
  }

  return (
    <Router>
      <div className="min-h-screen bg-dark-bg">
        {/* Navigation */}
        <nav className="bg-dark-surface shadow-dark-lg border-b border-dark-border">
          <div className="max-w-7xl mx-auto px-4">
            <div className="flex justify-between h-16">
              <div className="flex">
                <div className="flex-shrink-0 flex items-center">
                  <h1 className="text-2xl font-bold bg-gradient-to-r from-primary to-primary-light bg-clip-text text-transparent">
                    DotTrader
                  </h1>
                </div>
                <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
                  <NavLink to="/" end className={getLinkClass}>
                    Dashboard
                  </NavLink>
                  <NavLink to="/control" className={getLinkClass}>
                    Control Panel
                  </NavLink>
                  <NavLink to="/symbols" className={getLinkClass}>
                    Trading Config
                  </NavLink>
                  <NavLink to="/backtest" className={getLinkClass}>
                    Backtesting
                  </NavLink>
                  <NavLink to="/analytics" className={getLinkClass}>
                    Analytics
                  </NavLink>
                  <NavLink to="/settings" className={getLinkClass}>
                    Settings
                  </NavLink>
                </div>
              </div>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/control" element={<ControlPanel />} />
            <Route path="/symbols" element={<SymbolConfigurations />} />
            <Route path="/backtest" element={<Backtesting />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

export default App


