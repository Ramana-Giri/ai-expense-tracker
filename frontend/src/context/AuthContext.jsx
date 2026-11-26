import React, { createContext, useContext, useEffect, useState } from 'react'
import axios from 'axios'

const AuthContext = createContext(null)

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (token) axios.defaults.headers.common.Authorization = `Bearer ${token}`
    else delete axios.defaults.headers.common.Authorization
  }, [token])

  useEffect(() => {
    let active = true
    const fetchUser = async () => {
      if (!token) {
        setUser(null)
        setLoading(false)
        return
      }
      setLoading(true)
      try {
        axios.defaults.headers.common.Authorization = `Bearer ${token}`
        const response = await axios.get('/api/auth/me')
        if (active) setUser(response.data)
      } catch {
        localStorage.removeItem('token')
        delete axios.defaults.headers.common.Authorization
        if (active) {
          setToken(null)
          setUser(null)
        }
      } finally {
        if (active) setLoading(false)
      }
    }
    fetchUser()
    return () => { active = false }
  }, [token])

  const register = async (name, email, password) => {
    const response = await axios.post('/api/auth/register', { name, email, password })
    return response.data
  }

  const login = async (email, password, role = 'user') => {
    const response = await axios.post('/api/auth/login', { email, password, role })
    const accessToken = response.data.access_token
    localStorage.setItem('token', accessToken)
    axios.defaults.headers.common.Authorization = `Bearer ${accessToken}`
    setToken(accessToken)
    const me = await axios.get('/api/auth/me')
    setUser(me.data)
    setLoading(false)
    return { ...response.data, user: me.data }
  }

  const logout = () => {
    localStorage.removeItem('token')
    delete axios.defaults.headers.common.Authorization
    setToken(null)
    setUser(null)
    setLoading(false)
  }

  return (
    <AuthContext.Provider value={{ user, token, loading, register, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
