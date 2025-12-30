import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { configAPI } from '../services/api'

function Settings() {
  const queryClient = useQueryClient()
  const [editedVars, setEditedVars] = useState({})
  const [showRestartWarning, setShowRestartWarning] = useState(false)

  const { data: configData, isLoading } = useQuery({
    queryKey: ['env-vars'],
    queryFn: () => configAPI.getEnvVars().then(res => res.data),
  })

  const updateMutation = useMutation({
    mutationFn: (variables) => configAPI.updateMultipleEnvVars(variables),
    onSuccess: () => {
      setShowRestartWarning(true)
      setEditedVars({})
      queryClient.invalidateQueries(['env-vars'])
      alert('Settings saved successfully! Restart the backend for changes to take effect.')
    },
    onError: (error) => {
      alert(`Error saving settings: ${error.response?.data?.detail || error.message}`)
    },
  })

  const handleChange = (key, value) => {
    setEditedVars(prev => ({
      ...prev,
      [key]: value
    }))
  }

  const handleSave = (e) => {
    e.preventDefault()
    if (Object.keys(editedVars).length === 0) {
      alert('No changes to save')
      return
    }
    updateMutation.mutate(editedVars)
  }

  const handleReset = () => {
    setEditedVars({})
  }

  const getValue = (key) => {
    if (key in editedVars) {
      return editedVars[key]
    }
    return configData?.variables?.[key] || ''
  }

  const hasChanges = Object.keys(editedVars).length > 0

  if (isLoading) {
    return <div className="px-4 py-6 sm:px-0">Loading settings...</div>
  }

  return (
    <div className="px-4 py-6 sm:px-0">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Settings</h1>

      {showRestartWarning && (
        <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4 mb-6">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <p className="text-sm text-yellow-700">
                Settings have been saved. Please restart the backend server for changes to take effect.
              </p>
            </div>
          </div>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Application Settings */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Application Settings</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Trading Mode
              </label>
              <select
                value={getValue('TRADING_MODE')}
                onChange={(e) => handleChange('TRADING_MODE', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              >
                <option value="paper">Paper Trading (Simulated)</option>
                <option value="live">Live Trading (Real Money)</option>
              </select>
              <p className="mt-2 text-sm text-gray-500">
                {getValue('TRADING_MODE') === 'paper' 
                  ? 'Paper trading mode simulates trades without real money.'
                  : '⚠️ WARNING: Live trading mode will use real money!'}
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Check Interval (seconds)
              </label>
              <input
                type="number"
                value={getValue('CHECK_INTERVAL_SECONDS')}
                onChange={(e) => handleChange('CHECK_INTERVAL_SECONDS', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
              <p className="mt-2 text-sm text-gray-500">
                How often the bot checks for trading signals (default: 300 = 5 minutes)
              </p>
            </div>
          </div>
        </div>

        {/* Webull Credentials */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Webull Credentials</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Username/Email
              </label>
              <input
                type="text"
                value={getValue('WEBULL_USERNAME')}
                onChange={(e) => handleChange('WEBULL_USERNAME', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                placeholder="your@email.com"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Password
              </label>
              <input
                type="password"
                value={getValue('WEBULL_PASSWORD')}
                onChange={(e) => handleChange('WEBULL_PASSWORD', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                placeholder="Enter new password or leave masked to keep existing"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Device ID (optional)
              </label>
              <input
                type="text"
                value={getValue('WEBULL_DEVICE_ID')}
                onChange={(e) => handleChange('WEBULL_DEVICE_ID', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                placeholder="your_device_id"
              />
            </div>
          </div>
        </div>

        {/* Risk Management */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Risk Management</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Open Positions
              </label>
              <input
                type="number"
                value={getValue('MAX_POSITIONS')}
                onChange={(e) => handleChange('MAX_POSITIONS', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Position Size (%)
              </label>
              <input
                type="number"
                step="0.1"
                value={getValue('MAX_POSITION_SIZE_PERCENT')}
                onChange={(e) => handleChange('MAX_POSITION_SIZE_PERCENT', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Min Account Balance ($)
              </label>
              <input
                type="number"
                value={getValue('MIN_ACCOUNT_BALANCE')}
                onChange={(e) => handleChange('MIN_ACCOUNT_BALANCE', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Cooldown Period (minutes)
              </label>
              <input
                type="number"
                value={getValue('COOLDOWN_PERIOD_MINUTES')}
                onChange={(e) => handleChange('COOLDOWN_PERIOD_MINUTES', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>
          </div>
        </div>

        {/* Advanced Trading Options */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Advanced Trading Options</h2>
          <p className="text-sm text-gray-600 mb-4">
            Configure advanced features like scale-in, stop-loss, and take-profit strategies.
          </p>

          <div className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Scale-In Aggression: {getValue('SCALE_IN_AGGRESSION') || '25'}%
              </label>
              <input
                type="range"
                min="5"
                max="100"
                step="5"
                value={getValue('SCALE_IN_AGGRESSION') || '25'}
                onChange={(e) => handleChange('SCALE_IN_AGGRESSION', e.target.value)}
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
              />
              <p className="mt-2 text-sm text-gray-500">
                Controls how much of the max position size to buy per entry. Higher values = larger initial positions and faster scaling.
                Lower values = more gradual position building with multiple smaller entries.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Stop-Loss (%)
              </label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={getValue('STOP_LOSS_PCT') || '0'}
                onChange={(e) => handleChange('STOP_LOSS_PCT', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                placeholder="0 = disabled"
              />
              <p className="mt-2 text-sm text-gray-500">
                Automatically close position when loss reaches this percentage. Set to 0 to disable stop-loss protection.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Take-Profit (%)
              </label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="500"
                value={getValue('TAKE_PROFIT_PCT') || '0'}
                onChange={(e) => handleChange('TAKE_PROFIT_PCT', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                placeholder="0 = disabled"
              />
              <p className="mt-2 text-sm text-gray-500">
                Automatically close position when profit reaches this percentage. Set to 0 to rely on VMC sell signals only.
                <strong>Note:</strong> When enabled, VMC sell signals are ignored.
              </p>
            </div>
          </div>
        </div>

        {/* Options Settings */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Options Settings</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Options Expiry Days (~1 year)
              </label>
              <input
                type="number"
                value={getValue('OPTIONS_EXPIRY_DAYS')}
                onChange={(e) => handleChange('OPTIONS_EXPIRY_DAYS', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Min Open Interest
              </label>
              <input
                type="number"
                value={getValue('MIN_OPEN_INTEREST')}
                onChange={(e) => handleChange('MIN_OPEN_INTEREST', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Bid-Ask Spread (%)
              </label>
              <input
                type="number"
                step="0.1"
                value={getValue('MAX_BID_ASK_SPREAD_PERCENT')}
                onChange={(e) => handleChange('MAX_BID_ASK_SPREAD_PERCENT', e.target.value)}
                className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
              />
            </div>
          </div>
        </div>

        {/* Notifications */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Email Notifications</h2>
          
          <div className="space-y-4">
            <div className="flex items-start">
              <div className="flex items-center h-5">
                <input
                  type="checkbox"
                  checked={getValue('ENABLE_EMAIL_NOTIFICATIONS') === 'true'}
                  onChange={(e) => handleChange('ENABLE_EMAIL_NOTIFICATIONS', e.target.checked ? 'true' : 'false')}
                  className="focus:ring-indigo-500 h-4 w-4 text-indigo-600 border-gray-300 rounded"
                />
              </div>
              <div className="ml-3 text-sm">
                <label className="font-medium text-gray-700">
                  Enable Email Notifications
                </label>
                <p className="text-gray-500">
                  Receive trade alerts and daily summaries via email
                </p>
              </div>
            </div>

            {getValue('ENABLE_EMAIL_NOTIFICATIONS') === 'true' && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    SMTP Host
                  </label>
                  <input
                    type="text"
                    value={getValue('SMTP_HOST')}
                    onChange={(e) => handleChange('SMTP_HOST', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    placeholder="smtp.gmail.com"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    SMTP Port
                  </label>
                  <input
                    type="number"
                    value={getValue('SMTP_PORT')}
                    onChange={(e) => handleChange('SMTP_PORT', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    From Email
                  </label>
                  <input
                    type="email"
                    value={getValue('EMAIL_FROM')}
                    onChange={(e) => handleChange('EMAIL_FROM', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    To Email
                  </label>
                  <input
                    type="email"
                    value={getValue('EMAIL_TO')}
                    onChange={(e) => handleChange('EMAIL_TO', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    SMTP Username
                  </label>
                  <input
                    type="text"
                    value={getValue('SMTP_USERNAME')}
                    onChange={(e) => handleChange('SMTP_USERNAME', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    SMTP Password
                  </label>
                  <input
                    type="password"
                    value={getValue('SMTP_PASSWORD')}
                    onChange={(e) => handleChange('SMTP_PASSWORD', e.target.value)}
                    className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500 sm:text-sm"
                    placeholder="Enter new password or leave masked to keep existing"
                  />
                </div>
              </>
            )}
          </div>
        </div>

        {/* Save Buttons */}
        <div className="flex justify-between items-center">
          <div>
            {hasChanges && (
              <span className="text-sm text-gray-600">
                {Object.keys(editedVars).length} unsaved change(s)
              </span>
            )}
          </div>
          <div className="flex space-x-4">
            {hasChanges && (
              <button
                type="button"
                onClick={handleReset}
                className="bg-gray-300 text-gray-700 px-6 py-2 rounded-md hover:bg-gray-400"
              >
                Reset
              </button>
            )}
            <button
              type="submit"
              disabled={updateMutation.isPending || !hasChanges}
              className="bg-indigo-600 text-white px-6 py-2 rounded-md hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {updateMutation.isPending ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}

export default Settings
