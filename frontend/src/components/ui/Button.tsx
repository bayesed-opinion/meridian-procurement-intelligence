import type { ButtonHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost'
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
        'inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-all duration-200 active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100',
        variant === 'primary' &&
          'bg-brand-gradient text-white shadow-glow-blue hover:brightness-110 hover:shadow-glow-violet',
        variant === 'secondary' &&
          'border border-border bg-bg-elevated text-text-primary hover:border-accent-blue/50 hover:bg-bg-elevated/70',
        variant === 'ghost' &&
          'text-text-secondary hover:bg-bg-elevated hover:text-text-primary',
        className
      )}
      {...props}
    >
      {children}
    </button>
  )
}
