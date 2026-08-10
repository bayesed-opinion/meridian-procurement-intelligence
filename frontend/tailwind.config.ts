import type { Config } from 'tailwindcss'

export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: {
          primary: 'var(--bg-primary)',
          surface: 'var(--bg-surface)',
          elevated: 'var(--bg-elevated)',
        },
        accent: {
          red: 'var(--accent-red)',
          amber: 'var(--accent-amber)',
          green: 'var(--accent-green)',
          blue: 'var(--accent-blue)',
          violet: 'var(--accent-violet)',
        },
        text: {
          primary: 'var(--text-primary)',
          secondary: 'var(--text-secondary)',
          muted: 'var(--text-muted)',
        },
        border: 'var(--border)',
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      },
      backgroundImage: {
        'brand-gradient': 'linear-gradient(135deg, var(--accent-blue), var(--accent-violet))',
        'mesh-glow':
          'radial-gradient(ellipse 80% 50% at 20% -10%, rgba(77,158,255,0.18), transparent), radial-gradient(ellipse 60% 40% at 90% 0%, rgba(139,92,246,0.14), transparent)',
      },
      boxShadow: {
        'glow-blue': '0 0 0 1px rgba(77,158,255,0.4), 0 8px 24px -4px rgba(77,158,255,0.35)',
        'glow-red': '0 0 0 1px rgba(255,77,77,0.4), 0 8px 24px -4px rgba(255,77,77,0.35)',
        'glow-amber': '0 0 0 1px rgba(255,149,0,0.4), 0 8px 24px -4px rgba(255,149,0,0.35)',
        'glow-green': '0 0 0 1px rgba(0,200,81,0.4), 0 8px 24px -4px rgba(0,200,81,0.35)',
        'glow-violet': '0 0 0 1px rgba(139,92,246,0.4), 0 8px 24px -4px rgba(139,92,246,0.35)',
        card: '0 1px 2px rgba(0,0,0,0.4), 0 12px 32px -12px rgba(0,0,0,0.5)',
      },
      keyframes: {
        'alert-in': {
          from: { opacity: '0', transform: 'translateX(24px)' },
          to: { opacity: '1', transform: 'none' },
        },
        'pulse-ring': {
          '0%': { transform: 'scale(0.9)', opacity: '0.4' },
          '70%': { transform: 'scale(1.3)', opacity: '0' },
          '100%': { opacity: '0' },
        },
        'clause-pulse': {
          '0%, 100%': { background: 'transparent' },
          '50%': { background: 'rgba(255,77,77,0.18)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-400px 0' },
          '100%': { backgroundPosition: '400px 0' },
        },
        'fade-in-up': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to: { opacity: '1', transform: 'none' },
        },
        'fade-in': {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        'glow-pulse': {
          '0%, 100%': { opacity: '0.55' },
          '50%': { opacity: '1' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-3px)' },
        },
      },
      animation: {
        'alert-in': 'alert-in 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
        'pulse-ring': 'pulse-ring 2s infinite',
        'clause-pulse': 'clause-pulse 1.2s ease 2',
        shimmer: 'shimmer 1.6s ease-in-out infinite',
        'fade-in-up': 'fade-in-up 0.45s cubic-bezier(0.16, 1, 0.3, 1) both',
        'fade-in': 'fade-in 0.3s ease both',
        'glow-pulse': 'glow-pulse 2.2s ease-in-out infinite',
        float: 'float 3s ease-in-out infinite',
      },
      transitionTimingFunction: {
        spring: 'cubic-bezier(0.16, 1, 0.3, 1)',
      },
    },
  },
  plugins: [],
} satisfies Config
