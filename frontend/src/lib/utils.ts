import { type ClassValue, clsx } from 'clsx'

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs)
}

export function riskColorVar(score: number): string {
  if (score >= 70) return 'var(--accent-red)'
  if (score >= 40) return 'var(--accent-amber)'
  return 'var(--accent-green)'
}

export function tierColorVar(tier: string): string {
  switch (tier) {
    case 'high':
      return 'var(--accent-red)'
    case 'medium':
      return 'var(--accent-amber)'
    case 'low':
      return 'var(--accent-green)'
    default:
      return 'var(--text-muted)'
  }
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`
}
