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
    <header className="mb-5 flex items-end justify-between gap-4">
      <div>
        <div className="mono mb-1.5 flex items-center gap-2 text-[10.5px] font-medium uppercase tracking-widest text-accent-blue">
          <span className="h-1.5 w-1.5 rounded-full bg-brand-gradient shadow-glow-blue" />
          {eyebrow}
        </div>
        <h1 className="bg-gradient-to-r from-text-primary to-text-primary/80 bg-clip-text text-2xl font-semibold tracking-tight text-transparent">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-text-secondary">
            {description}
          </p>
        )}
      </div>
      {actions}
    </header>
  )
}
