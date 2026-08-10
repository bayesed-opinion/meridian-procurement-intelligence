import type { ButtonHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'glow' | 'danger'
}

export function Button({
  variant = 'secondary',
  className,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        'relative inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-all duration-200 active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100 backdrop-blur-md',
        variant === 'primary' &&
          'bg-gradient-to-r from-cyan-500 via-blue-600 to-indigo-600 text-white shadow-[0_0_20px_rgba(56,189,248,0.35)] hover:shadow-[0_0_28px_rgba(56,189,248,0.55)] hover:brightness-110 border border-cyan-400/30',
        variant === 'glow' &&
          'bg-gradient-to-r from-emerald-500 to-cyan-500 text-white shadow-[0_0_20px_rgba(5,223,114,0.35)] hover:shadow-[0_0_28px_rgba(5,223,114,0.55)] hover:brightness-110 border border-emerald-400/30',
        variant === 'secondary' &&
          'border border-white/[0.09] bg-[var(--bg-surface)] text-[var(--text-primary)] hover:border-cyan-500/40 hover:bg-white/[0.09] hover:text-white shadow-sm hover:shadow-[0_0_15px_rgba(56,189,248,0.15)]',
        variant === 'danger' &&
          'border border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20 hover:border-rose-500/60 shadow-[0_0_15px_rgba(244,63,94,0.2)]',
        variant === 'ghost' &&
          'text-[var(--text-secondary)] hover:bg-[var(--bg-surface)] hover:text-[var(--text-primary)]',
        className
      )}
      {...props}
    >
      {children}
    </button>
  )
}
