import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Search, ScrollText, Sun, Moon, LogOut, ChevronDown } from 'lucide-react'
import { NAV_ITEMS } from '@/lib/constants'
import { USE_MOCK } from '@/api/client'
import { DemoBadge } from '@/components/ui/DemoBadge'
import { useAuth } from '@/lib/auth'
import { useTheme } from '@/context/ThemeContext'

function moduleLabel(pathname: string): string {
  if (pathname.startsWith('/contracts/')) return 'Contract Report'
  return NAV_ITEMS.find((i) => i.path === pathname)?.label ?? 'Console'
}

export function Header() {
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const [query, setQuery] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)

  const results = query.trim()
    ? NAV_ITEMS.filter((i) =>
        i.label.toLowerCase().includes(query.trim().toLowerCase())
      )
    : NAV_ITEMS

  function goTo(path: string) {
    navigate(path)
    setSearchOpen(false)
    setQuery('')
  }

  return (
    <header className="relative z-20 flex h-14 shrink-0 items-center justify-between border-b border-border bg-bg-surface/70 px-6 backdrop-blur-xl">
      <div className="mono flex items-center gap-2 text-[11px] uppercase tracking-widest text-text-muted">
        Procurement Console
        <span className="text-text-muted">/</span>
        <span className="text-text-primary">{moduleLabel(location.pathname)}</span>
        {USE_MOCK && <DemoBadge />}
      </div>

      <div className="flex items-center gap-1.5">
        <div className="relative">
          <button
            onClick={() => setSearchOpen((o) => !o)}
            title="Jump to a module"
            className="flex h-8 w-8 items-center justify-center rounded-md text-text-muted transition-colors hover:bg-bg-elevated hover:text-text-primary"
          >
            <Search size={15} />
          </button>
          {searchOpen && (
            <>
              <div
                className="fixed inset-0 z-10"
                onClick={() => setSearchOpen(false)}
              />
              <div className="absolute right-0 top-10 z-20 w-64 rounded-md border border-border bg-bg-surface p-2 shadow-card">
                <input
                  autoFocus
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Jump to a module…"
                  className="mono w-full rounded border border-border bg-bg-elevated px-2.5 py-1.5 text-xs text-text-primary outline-none focus:border-accent-blue/50"
                />
                <div className="mt-1.5 flex max-h-64 flex-col gap-0.5 overflow-y-auto">
                  {results.map((r) => (
                    <button
                      key={r.path}
                      onClick={() => goTo(r.path)}
                      className="flex items-center gap-2 rounded px-2 py-1.5 text-left text-xs text-text-secondary transition-colors hover:bg-bg-elevated hover:text-text-primary"
                    >
                      <r.icon size={13} />
                      {r.label}
                    </button>
                  ))}
                  {results.length === 0 && (
                    <div className="px-2 py-2 text-xs text-text-muted">
                      No matches.
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </div>

        <button
          onClick={() => navigate('/audit')}
          title="Audit trail"
          className="flex h-8 w-8 items-center justify-center rounded-md text-text-muted transition-colors hover:bg-bg-elevated hover:text-text-primary"
        >
          <ScrollText size={15} />
        </button>

        <button
          onClick={toggleTheme}
          title={theme === 'dark' ? 'Switch to day theme' : 'Switch to night theme'}
          className="flex h-8 w-8 items-center justify-center rounded-md text-text-muted transition-colors hover:bg-bg-elevated hover:text-text-primary"
        >
          {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
        </button>

        {user && (
          <div className="relative ml-1">
            <button
              onClick={() => setMenuOpen((o) => !o)}
              className="flex items-center gap-1.5 rounded-md py-1 pl-1 pr-2 transition-colors hover:bg-bg-elevated"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-gradient text-[10.5px] font-semibold text-white">
                {user.initials}
              </span>
              <ChevronDown size={13} className="text-text-muted" />
            </button>
            {menuOpen && (
              <>
                <div
                  className="fixed inset-0 z-10"
                  onClick={() => setMenuOpen(false)}
                />
                <div className="absolute right-0 top-10 z-20 w-56 rounded-md border border-border bg-bg-surface p-3 shadow-card">
                  <div className="truncate text-[13px] font-medium text-text-primary">
                    {user.name}
                  </div>
                  <div className="mono mt-0.5 truncate text-[10.5px] text-text-muted">
                    {user.email}
                  </div>
                  <button
                    onClick={() => {
                      logout()
                      setMenuOpen(false)
                    }}
                    className="mt-3 flex w-full items-center gap-2 rounded-md border border-border px-2.5 py-1.5 text-xs text-text-secondary transition-colors hover:border-accent-red/40 hover:text-accent-red"
                  >
                    <LogOut size={13} /> Sign out
                  </button>
                </div>
              </>
            )}
          </div>
        )}
      </div>
    </header>
  )
}
