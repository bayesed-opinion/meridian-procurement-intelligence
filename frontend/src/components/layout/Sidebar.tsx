import { NavLink } from 'react-router-dom'
import { NAV_ITEMS } from '@/lib/constants'
import { cn } from '@/lib/utils'
import { ShieldCheck, Activity, Sun, Moon } from 'lucide-react'
import { useTheme } from '@/context/ThemeContext'

export function Sidebar() {
  const { theme, toggleTheme } = useTheme()

  return (
    <aside className="relative z-20 flex w-60 min-w-60 flex-col border-r border-[var(--border)] bg-[var(--sidebar-bg)]/70 px-3.5 py-5 backdrop-blur-2xl transition-colors duration-300">
      {/* Brand Logo & Glow */}
      <div className="flex items-center justify-between px-2 pb-7">
        <div className="flex items-center gap-3">
          <div className="relative flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-tr from-cyan-500 via-blue-600 to-indigo-600 shadow-[0_0_20px_rgba(56,189,248,0.4)]">
            <ShieldCheck size={18} className="text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.8)]" />
            <span className="absolute inset-0 rounded-xl bg-gradient-to-tr from-cyan-400 to-indigo-500 blur-sm opacity-50 -z-10 animate-pulse" />
          </div>
          <div>
            <div className="bg-gradient-to-r from-slate-900 via-slate-700 to-slate-500 dark:from-white dark:via-slate-100 dark:to-slate-300 bg-clip-text text-base font-bold tracking-tight text-transparent">
              Meridian
            </div>
            <div className="text-[10px] font-medium tracking-widest uppercase text-cyan-500 dark:text-cyan-400/90 font-mono flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 animate-ping" />
              Intelligence
            </div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <div className="flex items-center justify-between px-2 pb-2 text-[10.5px] font-semibold uppercase tracking-wider text-[var(--text-secondary)] font-mono">
        <span>Navigation</span>
        
        {/* Theme Toggle Button */}
        <button 
          onClick={toggleTheme} 
          className="p-1 rounded-md hover:bg-slate-200 dark:hover:bg-white/[0.08] text-[var(--text-secondary)] dark:text-[var(--text-secondary)] transition-colors"
          title="Toggle theme"
        >
          {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
        </button>
      </div>

      <nav className="flex flex-1 flex-col gap-1">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === '/'}
            className={({ isActive }) =>
              cn(
                'group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium transition-all duration-200',
                isActive
                  ? 'bg-gradient-to-r from-cyan-500/15 via-blue-500/10 to-transparent text-cyan-600 dark:text-cyan-300 border border-cyan-500/30 shadow-[0_0_20px_rgba(6,182,212,0.15)] font-semibold'
                  : 'text-[var(--text-secondary)] dark:text-[var(--text-secondary)] hover:bg-slate-200 dark:hover:bg-[var(--bg-surface)] hover:text-slate-900 dark:hover:text-[var(--text-primary)] hover:translate-x-1'
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute inset-y-2 left-0 w-[3px] rounded-full bg-cyan-500 dark:bg-cyan-400 shadow-[0_0_10px_#22d3ee]" />
                )}
                <item.icon
                  size={17}
                  className={cn(
                    'transition-all duration-200 group-hover:scale-110',
                    isActive ? 'text-cyan-500 dark:text-cyan-400 drop-shadow-[0_0_8px_rgba(6,182,212,0.6)]' : 'text-[var(--text-secondary)] dark:text-[var(--text-secondary)]'
                  )}
                />
                <span className="truncate">{item.label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Live System Status Card */}
      <div className="mt-auto pt-4">
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-surface)] dark:bg-[var(--bg-surface)] bg-slate-100 p-3 backdrop-blur-md">
          <div className="flex items-center justify-between text-[11px] text-[var(--text-secondary)] dark:text-[var(--text-secondary)] mb-1.5">
            <span className="flex items-center gap-1.5 text-emerald-500 dark:text-emerald-400 font-mono">
              <Activity size={12} className="animate-pulse" />
              Engine Online
            </span>
            <span className="text-[10px] font-mono text-[var(--text-secondary)] dark:text-[var(--text-secondary)]">v1.0-prod</span>
          </div>
          <div className="text-[11px] text-[var(--text-secondary)] dark:text-[var(--text-secondary)] leading-snug">
            Gemini 2.5 Flash + Cloud TTS
          </div>
        </div>
      </div>
    </aside>
  )
}
