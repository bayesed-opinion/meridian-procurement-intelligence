import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { Navigate, useLocation } from 'react-router-dom'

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

// Frontend-only preview build — there is no OAuth backend wired up yet, so
// "Sign in with Google" resolves to this fixture instead of a real account.
const DEMO_USER: MeridianUser = {
  name: 'Ananya Rao',
  email: 'a.rao@buildcorp.in',
  initials: 'AR',
}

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
    setIsAuthenticating(true)
    await new Promise((resolve) => setTimeout(resolve, 900))
    setUser(DEMO_USER)
    setIsAuthenticating(false)
  }

  function logout() {
    setUser(null)
  }

  return (
    <AuthContext.Provider
      value={{ user, isAuthenticated: !!user, isAuthenticating, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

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
