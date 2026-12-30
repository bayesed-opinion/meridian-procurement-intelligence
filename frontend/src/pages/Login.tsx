import { useState } from 'react'
import { Navigate, useLocation, useNavigate, Link } from 'react-router-dom'
import { ShieldCheck, Loader2 } from 'lucide-react'
import { USE_MOCK } from '@/api/client'
import { useAuth } from '@/lib/auth'

function GoogleMark() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M17.64 9.2c0-.64-.06-1.25-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.9c1.7-1.57 2.7-3.88 2.7-6.62z"
      />
      <path
        fill="#34A853"
        d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.9-2.26c-.81.54-1.85.86-3.06.86-2.35 0-4.34-1.59-5.05-3.72H.98v2.33A9 9 0 0 0 9 18z"
      />
      <path
        fill="#FBBC05"
        d="M3.95 10.7A5.4 5.4 0 0 1 3.67 9c0-.59.1-1.17.28-1.7V4.97H.98A9 9 0 0 0 0 9c0 1.45.35 2.83.98 4.03l2.97-2.33z"
      />
      <path
        fill="#EA4335"
        d="M9 3.58c1.32 0 2.51.46 3.44 1.35l2.58-2.58C13.46.89 11.43 0 9 0A9 9 0 0 0 .98 4.97l2.97 2.33C4.66 5.17 6.65 3.58 9 3.58z"
      />
    </svg>
  )
}

export default function Login() {
  const { isAuthenticated, isAuthenticating, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [error, setError] = useState(false)

  const from =
    (location.state as { from?: Location })?.from?.pathname ?? '/dashboard'

  if (isAuthenticated) {
    return <Navigate to={from} replace />
  }

  async function handleGoogleSignIn() {
    setError(false)
    try {
      await login()
      navigate(from, { replace: true })
    } catch {
      setError(true)
      const btnContainer = document.getElementById('google-signin-button')
      if (btnContainer && typeof google !== 'undefined') {
        google.accounts.id.renderButton(btnContainer, { 
          theme: 'outline', 
          size: 'large',
        })
      }
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center bg-bg-primary px-6 text-text-primary">
      <div className="app-mesh" />

      <Link
        to="/"
        className="absolute left-8 top-7 flex items-baseline gap-1.5 text-lg font-semibold tracking-tight"
      >
        MERIDIAN<span className="text-accent-blue">.</span>
      </Link>

      <div className="relative z-10 w-full max-w-[400px]">
        <div className="mono mb-5 flex items-center justify-center gap-2 text-[11px] uppercase tracking-[0.14em] text-accent-blue">
          <span className="h-px w-5 bg-accent-blue" />
          Procurement Integrity Console
          <span className="h-px w-5 bg-accent-blue" />
        </div>

        <div className="rounded-lg border border-border bg-bg-surface p-8 shadow-card">
          <div className="mb-1 flex items-center gap-2">
            <ShieldCheck size={18} className="text-accent-blue" />
            <span className="mono text-[11px] uppercase tracking-widest text-text-muted">
              Access · Level 3
            </span>
          </div>
          <h1 className="mt-2 text-2xl font-semibold">
            Sign in to Meridian
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-text-secondary">
            Authenticate with your workspace Google account to reach the
            procurement console — contracts, ghost PO watchlist, vendor
            scoring, and the full audit trail.
          </p>

          <button
            onClick={handleGoogleSignIn}
            disabled={isAuthenticating}
            className="mt-7 flex w-full items-center justify-center gap-3 rounded-md border border-[#dadce0] bg-white px-4 py-2.5 text-sm font-medium text-[#1f1f1f] transition-all duration-200 hover:brightness-95 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-70"
          >
            {isAuthenticating ? (
              <Loader2 size={17} className="animate-spin" />
            ) : (
              !USE_MOCK && <GoogleMark />
            )}
            {isAuthenticating
              ? 'Verifying credentials…'
              : USE_MOCK
                ? 'Open with demo data'
                : 'Sign in with Google'}
          </button>

          {error && (
            <p className="mt-3 text-center text-xs text-accent-red">
              Sign-in failed. Try again.
            </p>
          )}

          <div id="google-signin-button" className="mt-4 flex justify-center empty:hidden"></div>
        </div>

        <div className="mt-6 text-center">
          <Link
            to="/"
            className="mono text-[11px] uppercase tracking-wide text-text-muted transition-colors hover:text-accent-blue"
          >
            &larr; Back to overview
          </Link>
        </div>
      </div>
    </div>
  )
}
