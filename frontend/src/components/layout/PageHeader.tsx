import type { ReactNode } from 'react'

interface PageHeaderProps {
  eyebrow: string
  title: string
  description?: string
  actions?: ReactNode
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: PageHeaderProps) {
  return (
    <header className="mb-6 flex flex-col md:flex-row md:items-end justify-between gap-4">
      <div>
        <div className="mono mb-2 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-widest text-cyan-600 dark:text-cyan-400">
          <span className="h-2 w-2 rounded-full bg-cyan-500 dark:bg-cyan-400 shadow-[0_0_10px_#22d3ee] animate-pulse" />
          {eyebrow}
        </div>
        <h1 className="bg-gradient-to-r from-slate-900 via-slate-700 to-slate-500 dark:from-white dark:via-slate-100 dark:to-slate-300 bg-clip-text text-2xl md:text-3xl font-extrabold tracking-tight text-transparent drop-shadow-sm">
          {title}
        </h1>
        {description && (
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-[var(--text-secondary)] font-normal">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="shrink-0">{actions}</div>}
    </header>
  )
}
