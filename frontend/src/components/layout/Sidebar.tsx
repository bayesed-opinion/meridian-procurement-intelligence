import { NavLink } from 'react-router-dom'
import { NAV_ITEMS } from '@/lib/constants'
import { cn } from '@/lib/utils'

export function Sidebar() {
  return (
    <aside className="relative z-10 flex w-56 min-w-56 flex-col border-r border-border bg-bg-surface/80 px-2.5 py-4 backdrop-blur-xl">
      <div className="flex items-center gap-2.5 px-2.5 pb-6">
        <span className="relative flex h-6 w-6 items-center justify-center rounded-md bg-brand-gradient shadow-glow-blue">
          <span className="absolute inset-0 animate-glow-pulse rounded-md bg-brand-gradient blur-md" />
          <span className="relative h-1.5 w-1.5 rounded-full bg-white" />
        </span>
        <span className="bg-brand-gradient bg-clip-text text-lg font-bold tracking-tight text-transparent">
          Meridian
        </span>
      </div>
      <nav className="flex flex-1 flex-col gap-0.5">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === '/'}
            className={({ isActive }) =>
              cn(
                'group relative flex items-center gap-2.5 overflow-hidden rounded-md px-2.5 py-2 text-[13.5px] font-medium text-text-secondary transition-all duration-200 hover:translate-x-0.5 hover:bg-bg-elevated hover:text-text-primary',
                isActive &&
                  'bg-accent-blue/10 text-accent-blue hover:translate-x-0 hover:bg-accent-blue/10 hover:text-accent-blue'
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute inset-y-1 left-0 w-[3px] rounded-full bg-brand-gradient shadow-glow-blue" />
                )}
                <item.icon
                  size={16}
                  className={cn(
                    'transition-transform duration-200 group-hover:scale-110',
                    isActive && 'text-accent-blue'
                  )}
                />
                {item.label}
              </>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="mono mt-auto rounded-md border border-dashed border-border px-2.5 py-2 text-[10.5px] leading-relaxed text-text-muted">
        Meridian v0.1 &middot; demo build
      </div>
    </aside>
  )
}
