import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { apiRequest, AUTH_TOKEN_KEY } from '../services/api'

export type UserRole = 'ADMIN' | 'TEACHER'

export interface AuthUser {
  id: number
  full_name: string
  email: string
  role: UserRole
  specialty: string | null
  is_active: boolean
  created_at: string
}

interface LoginResponse {
  access_token: string
  token_type: 'bearer'
}

interface AuthContextValue {
  user: AuthUser | null
  loading: boolean
  authError: string
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  retrySession: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [loading, setLoading] = useState(true)
  const [authError, setAuthError] = useState('')

  const logout = useCallback(() => {
    window.sessionStorage.removeItem(AUTH_TOKEN_KEY)
    setUser(null)
    setAuthError('')
  }, [])

  const retrySession = useCallback(async () => {
    const token = window.sessionStorage.getItem(AUTH_TOKEN_KEY)
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    setLoading(true)
    setAuthError('')
    try {
      setUser(await apiRequest<AuthUser>('/auth/me', { token }))
    } catch (error) {
      if (error instanceof Error && 'status' in error && error.status !== 401) {
        setAuthError(error.message)
      } else {
        logout()
      }
    } finally {
      setLoading(false)
    }
  }, [logout])

  useEffect(() => {
    const handleExpired = () => {
      setUser(null)
      setAuthError('')
      setLoading(false)
    }
    window.addEventListener('iam:auth-expired', handleExpired)
    void retrySession()
    return () => window.removeEventListener('iam:auth-expired', handleExpired)
  }, [retrySession])

  const login = useCallback(async (email: string, password: string) => {
    window.sessionStorage.removeItem(AUTH_TOKEN_KEY)
    setAuthError('')
    const result = await apiRequest<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    window.sessionStorage.setItem(AUTH_TOKEN_KEY, result.access_token)
    try {
      const currentUser = await apiRequest<AuthUser>('/auth/me', { token: result.access_token })
      setUser(currentUser)
    } catch (error) {
      logout()
      throw error
    }
  }, [logout])

  return <AuthContext.Provider value={{ user, loading, authError, login, logout, retrySession }}>
    {children}
  </AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth deve ser usado dentro de AuthProvider.')
  return value
}
