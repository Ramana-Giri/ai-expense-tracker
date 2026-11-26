import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { LogIn } from 'lucide-react'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loginType, setLoginType] = useState('user')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const result = await login(email, password, loginType)
      
      // Give a moment for token to be set and user to be fetched
      setTimeout(() => {
        navigate('/dashboard')
      }, 500)
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 'Login failed. Please check your email and password.'
      setError(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-lg shadow-lg p-8">
          <div className="flex items-center justify-center mb-8">
            <div className="bg-blue-600 p-3 rounded-lg">
              <LogIn className="text-white" size={24} />
            </div>
          </div>
          
          <h1 className="text-3xl font-bold text-center text-gray-900 mb-2">
            AI Expense Tracker
          </h1>
          <p className="text-center text-gray-600 mb-8">
            Manage your finances with AI assistance
          </p>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
              <p className="font-semibold">Login Failed</p>
              <p className="text-sm mt-1">{error}</p>
            </div>
          )}

          <div className="grid grid-cols-2 gap-2 mb-5 rounded-lg bg-gray-100 p-1">
            <button type="button" onClick={() => setLoginType('user')} className={`py-2 rounded-md text-sm font-semibold ${loginType === 'user' ? 'bg-white text-blue-700 shadow' : 'text-gray-600'}`}>User Login</button>
            <button type="button" onClick={() => setLoginType('developer')} className={`py-2 rounded-md text-sm font-semibold ${loginType === 'developer' ? 'bg-white text-purple-700 shadow' : 'text-gray-600'}`}>Developer Login</button>
          </div>
          <p className="text-xs text-gray-500 mb-4">Developer access is restricted to email addresses allow-listed by the application administrator.</p>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="you@example.com"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="••••••••"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-2 px-4 rounded-lg transition-colors"
            >
              {loading ? 'Signing in...' : loginType === 'developer' ? 'Sign in to Developer Console' : 'Sign In'}
            </button>
          </form>

          <p className="text-center text-gray-600 mt-6">
            Don't have an account?{' '}
            <Link to="/register" className="text-blue-600 hover:text-blue-700 font-semibold">
              Register here
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
