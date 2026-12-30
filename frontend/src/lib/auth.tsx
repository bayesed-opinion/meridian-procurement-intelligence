import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { apiClient, USE_MOCK } from '@/api/client'

export interface MeridianUser {
  name: string
  email: string
  initials: string
}

interface AuthContextValue {
  user: MeridianUser | null
  isAuthenticated: boolean
  isAuthenticating: boolean
  login: () => Promise<void>
  logout: () => void
}

const STORAGE_KEY = 'meridian.auth.user'

const AuthContext = createContext<AuthContextValue | null>(null)

function readStoredUser(): MeridianUser | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as MeridianUser) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<MeridianUser | null>(readStoredUser)
  const [isAuthenticating, setIsAuthenticating] = useState(false)

  useEffect(() => {
    if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user))
    else localStorage.removeItem(STORAGE_KEY)
  }, [user])

  async function login() {
    if (USE_MOCK) {
      setUser({ name: 'Demo user', email: 'demo@example.com', initials: 'DU' })
      return
    }
    setIsAuthenticating(true)
    try {
      await new Promise<void>((resolve, reject) => {
        google.accounts.id.initialize({
          client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID ?? '',
          callback: async (response) => {
            try {
              const res = await apiClient.post('/auth/google', {
                id_token: response.credential,
              })
              
              localStorage.setItem('meridian_token', res.data.access_token)
              
              const payload = JSON.parse(
                decodeURIComponent(
                  window.atob(response.credential.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))
                    .split('')
                    .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
                    .join('')
                )
              )
              
              const name = res.data.user?.name || payload.name || 'User'
              const email = res.data.user?.email || payload.email || ''
              
              const initials = name
                .split(' ')
                .map((n: string) => n[0])
                .join('')
                .substring(0, 2)
                .toUpperCase()
              
              setUser({ name, email, initials })
              resolve()
            } catch (err) {
              reject(err)
            }
          },
        })

        google.accounts.id.prompt((notification) => {
          if (notification.isNotDisplayed() || notification.isSkippedMoment()) {
            reject(new Error('One Tap not displayed or skipped'))
          }
        })
      })
    } finally {
      setIsAuthenticating(false)
    }
  }

  function logout() {
    setUser(null)
    localStorage.removeItem('meridian_token')
    if (typeof google !== 'undefined') {
      google.accounts.id.disableAutoSelect()
    }
  }

  return (
    <AuthContext.Provider
      value={{ user, isAuthenticated: !!user, isAuthenticating, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth()
  const location = useLocation()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return <>{children}</>
}
