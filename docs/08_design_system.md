# Meridian — Design System
## Engineering Handbook · Part 8

---

## 1. TYPOGRAPHY

```css
/* Font stack — Inter from Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;

  /* Scale */
  --text-xs: 0.75rem;     /* 12px — labels, badges */
  --text-sm: 0.875rem;    /* 14px — body secondary */
  --text-base: 1rem;      /* 16px — body primary */
  --text-lg: 1.125rem;    /* 18px — section headers */
  --text-xl: 1.25rem;     /* 20px — page subtitles */
  --text-2xl: 1.5rem;     /* 24px — page titles */
  --text-3xl: 1.875rem;   /* 30px — hero numbers (risk score) */
  --text-4xl: 2.25rem;    /* 36px — dashboard score display */

  /* Weights */
  --font-normal: 400;
  --font-medium: 500;
  --font-semibold: 600;
  --font-bold: 700;

  /* Line heights */
  --leading-tight: 1.25;
  --leading-normal: 1.5;
  --leading-relaxed: 1.75;
}
```

---

## 2. SPACING

```css
:root {
  --space-0: 0;
  --space-1: 0.25rem;   /* 4px */
  --space-2: 0.5rem;    /* 8px */
  --space-3: 0.75rem;   /* 12px */
  --space-4: 1rem;      /* 16px */
  --space-5: 1.25rem;   /* 20px */
  --space-6: 1.5rem;    /* 24px */
  --space-8: 2rem;      /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3rem;     /* 48px */
  --space-16: 4rem;     /* 64px */

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-collapsed: 64px;
  --content-max-width: 1280px;
  --card-padding: var(--space-5);
  --section-gap: var(--space-8);
}
```

---

## 3. COLOR PALETTE

```css
:root {
  /* Brand */
  --brand-50: #EEF2FF;
  --brand-100: #E0E7FF;
  --brand-200: #C7D2FE;
  --brand-400: #818CF8;
  --brand-500: #6366F1;   /* Primary — Indigo */
  --brand-600: #4F46E5;
  --brand-700: #4338CA;

  /* Neutrals (Slate) */
  --neutral-50: #F8FAFC;
  --neutral-100: #F1F5F9;
  --neutral-200: #E2E8F0;
  --neutral-300: #CBD5E1;
  --neutral-400: #94A3B8;
  --neutral-500: #64748B;
  --neutral-600: #475569;
  --neutral-700: #334155;
  --neutral-800: #1E293B;
  --neutral-900: #0F172A;
  --neutral-950: #020617;

  /* Surfaces */
  --bg-primary: #0F172A;      /* Dark mode background */
  --bg-secondary: #1E293B;    /* Card background */
  --bg-tertiary: #334155;     /* Hover/active backgrounds */
  --bg-surface: #1A2332;      /* Elevated surfaces */
  --border-default: #334155;
  --border-subtle: #1E293B;

  /* Text */
  --text-primary: #F8FAFC;
  --text-secondary: #94A3B8;
  --text-tertiary: #64748B;
  --text-inverse: #0F172A;
}
```

---

## 4. RISK COLORS (3-Tier System)

```css
:root {
  /* High Risk — NOT neon red. Muted, enterprise-appropriate. */
  --risk-high: #EF4444;
  --risk-high-bg: rgba(239, 68, 68, 0.1);
  --risk-high-border: rgba(239, 68, 68, 0.3);
  --risk-high-text: #FCA5A5;

  /* Medium Risk — Warm amber */
  --risk-medium: #F59E0B;
  --risk-medium-bg: rgba(245, 158, 11, 0.1);
  --risk-medium-border: rgba(245, 158, 11, 0.3);
  --risk-medium-text: #FCD34D;

  /* Low Risk — Soft green */
  --risk-low: #10B981;
  --risk-low-bg: rgba(16, 185, 129, 0.1);
  --risk-low-border: rgba(16, 185, 129, 0.3);
  --risk-low-text: #6EE7B7;

  /* Unscored — Neutral grey */
  --risk-unscored: #6B7280;
  --risk-unscored-bg: rgba(107, 114, 128, 0.1);
  --risk-unscored-border: rgba(107, 114, 128, 0.3);
  --risk-unscored-text: #9CA3AF;
}
```

Usage: Every risk indicator across the product uses these exact tokens. Consistent everywhere — clause cards, PO bars, vendor scores, dashboard cards.

---

## 5. BUTTONS

```css
/* Primary — main actions */
.btn-primary {
  background: var(--brand-500);
  color: white;
  padding: var(--space-2) var(--space-4);
  border-radius: 8px;
  font-weight: var(--font-medium);
  font-size: var(--text-sm);
  transition: all 150ms ease-out;
  border: 1px solid transparent;
}
.btn-primary:hover { background: var(--brand-600); transform: translateY(-1px); }
.btn-primary:active { background: var(--brand-700); transform: translateY(0); }

/* Secondary — less prominent actions */
.btn-secondary {
  background: transparent;
  color: var(--text-secondary);
  border: 1px solid var(--border-default);
  padding: var(--space-2) var(--space-4);
  border-radius: 8px;
  font-weight: var(--font-medium);
  font-size: var(--text-sm);
  transition: all 150ms ease-out;
}
.btn-secondary:hover { background: var(--bg-tertiary); color: var(--text-primary); }

/* Danger — destructive actions */
.btn-danger {
  background: rgba(239, 68, 68, 0.1);
  color: var(--risk-high-text);
  border: 1px solid var(--risk-high-border);
  padding: var(--space-2) var(--space-4);
  border-radius: 8px;
  font-weight: var(--font-medium);
  transition: all 150ms ease-out;
}
.btn-danger:hover { background: rgba(239, 68, 68, 0.2); }

/* Ghost — minimal actions */
.btn-ghost {
  background: transparent;
  color: var(--text-secondary);
  padding: var(--space-2) var(--space-3);
  border-radius: 6px;
  border: none;
  transition: all 150ms ease-out;
}
.btn-ghost:hover { background: var(--bg-tertiary); color: var(--text-primary); }
```

---

## 6. CARDS

```css
.card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-default);
  border-radius: 12px;
  padding: var(--card-padding);
  transition: all 200ms ease-out;
}
.card:hover {
  border-color: var(--brand-400);
  box-shadow: 0 0 0 1px var(--brand-400);
}

/* Risk Card — left border colored by tier */
.card-risk {
  border-left: 3px solid var(--risk-high);  /* dynamically set per tier */
  background: var(--risk-high-bg);
}

/* Metric Card — dashboard summary */
.card-metric {
  text-align: center;
  min-width: 180px;
}
.card-metric .metric-value {
  font-size: var(--text-3xl);
  font-weight: var(--font-bold);
  color: var(--text-primary);
}
.card-metric .metric-label {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  margin-top: var(--space-1);
}

/* Alert Card — contradiction detection */
.card-alert {
  background: var(--risk-high-bg);
  border: 1px solid var(--risk-high-border);
  border-left: 4px solid var(--risk-high);
  border-radius: 8px;
  padding: var(--space-4);
  animation: slideInUp 500ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
```

---

## 7. TABLES

```css
.table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}
.table th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid var(--border-default);
}
.table td {
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-sm);
  color: var(--text-primary);
  border-bottom: 1px solid var(--border-subtle);
}
.table tr:hover td { background: var(--bg-tertiary); }
.table tr.expandable { cursor: pointer; }
```

---

## 8. CHARTS (Recharts config)

```javascript
// Consistent chart theme
const chartTheme = {
  colors: ['#6366F1', '#818CF8', '#A5B4FC', '#C7D2FE'],
  riskColors: { high: '#EF4444', medium: '#F59E0B', low: '#10B981' },
  axisStyle: { stroke: '#334155', fontSize: 12, fill: '#94A3B8' },
  gridStyle: { stroke: '#1E293B' },
  tooltipStyle: {
    backgroundColor: '#1E293B',
    border: '1px solid #334155',
    borderRadius: '8px',
    color: '#F8FAFC',
    fontSize: '13px'
  },
  radarStyle: { fill: '#6366F1', fillOpacity: 0.2, stroke: '#6366F1' }
};

// Risk bar component config
const riskBarConfig = {
  height: 8,
  borderRadius: 4,
  background: '#334155',
  fill: (score) =>
    score >= 70 ? '#EF4444' : score >= 40 ? '#F59E0B' : '#10B981'
};
```

---

## 9. STATUS CHIPS

```css
.chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 2px 8px;
  border-radius: 9999px;
  font-size: var(--text-xs);
  font-weight: var(--font-medium);
}

.chip-high    { background: var(--risk-high-bg);    color: var(--risk-high-text);    border: 1px solid var(--risk-high-border); }
.chip-medium  { background: var(--risk-medium-bg);  color: var(--risk-medium-text);  border: 1px solid var(--risk-medium-border); }
.chip-low     { background: var(--risk-low-bg);     color: var(--risk-low-text);     border: 1px solid var(--risk-low-border); }
.chip-unscored{ background: var(--risk-unscored-bg);color: var(--risk-unscored-text);border: 1px solid var(--risk-unscored-border); }

.chip-processing { background: rgba(99, 102, 241, 0.1); color: #A5B4FC; border: 1px solid rgba(99, 102, 241, 0.3); }
.chip-scored     { background: rgba(16, 185, 129, 0.1); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.3); }
.chip-error      { background: rgba(239, 68, 68, 0.1);  color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.3); }
```

---

## 10. ICONS

Use **Lucide React** (lightweight, consistent, MIT license):

| Context | Icon | Usage |
|---------|------|-------|
| Mic idle | `Mic` | Voice button default |
| Mic active | `MicOff` | Recording state |
| Risk high | `AlertTriangle` | High-risk indicators |
| Risk medium | `AlertCircle` | Medium-risk indicators |
| Risk low | `CheckCircle` | Low-risk indicators |
| Contract | `FileText` | Contract references |
| Vendor | `Building2` | Vendor references |
| PO | `Package` | Purchase order references |
| Audit | `ClipboardList` | Audit trail |
| Expand | `ChevronRight` / `ChevronDown` | Accordion toggle |
| Upload | `Upload` | Upload CTA |
| Graph | `GitBranch` | Collusion graph |
| Refresh | `RefreshCw` | Recompute actions |
| Speaker | `Volume2` / `VolumeX` | Audio controls |

---

## 11. VOICE COMPONENTS

```css
/* Mic button — persistent, bottom-left of sidebar */
.voice-mic {
  width: 48px; height: 48px;
  border-radius: 50%;
  background: var(--brand-500);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer;
  transition: all 200ms ease-out;
  position: relative;
}
.voice-mic.idle::after {
  content: '';
  position: absolute; inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--brand-400);
  animation: pulse 2s ease-in-out infinite;
}
.voice-mic.listening { background: #EF4444; }
.voice-mic.processing { background: var(--brand-600); }
.voice-mic.speaking { background: var(--brand-400); }

/* Waveform — used in briefing bar and negotiation sim */
.waveform {
  display: flex;
  align-items: center;
  gap: 2px;
  height: 32px;
}
.waveform-bar {
  width: 3px;
  background: var(--brand-400);
  border-radius: 2px;
  animation: wave var(--duration) ease-in-out infinite;
}

/* Response panel — slides up from bottom */
.voice-panel {
  position: fixed;
  bottom: 0; left: var(--sidebar-width); right: 0;
  max-height: 300px;
  background: var(--bg-surface);
  border-top: 1px solid var(--border-default);
  padding: var(--space-4);
  transform: translateY(100%);
  transition: transform 300ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
.voice-panel.visible { transform: translateY(0); }
```

---

## 12. ANIMATION TIMING

```css
:root {
  /* Durations */
  --duration-instant: 100ms;
  --duration-fast: 150ms;
  --duration-normal: 200ms;
  --duration-slow: 300ms;
  --duration-emphasis: 500ms;

  /* Easings */
  --ease-out: cubic-bezier(0.33, 1, 0.68, 1);
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
  --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);
}

@keyframes pulse {
  0%, 100% { opacity: 0.4; transform: scale(1); }
  50% { opacity: 0.8; transform: scale(1.1); }
}

@keyframes slideInUp {
  from { transform: translateY(20px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

@keyframes wave {
  0%, 100% { height: 4px; }
  50% { height: var(--wave-height, 24px); }
}

@keyframes countUp {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes skeletonPulse {
  0%, 100% { opacity: 0.4; }
  50% { opacity: 0.8; }
}
```

| Context | Animation | Duration | Easing |
|---------|-----------|----------|--------|
| Card hover | scale(1.02) | 150ms | ease-out |
| Accordion expand | height auto | 200ms | ease-out |
| Alert card entrance | slideInUp | 500ms | spring |
| Vendor re-order | translateY | 400ms | spring |
| Voice panel show | translateY | 300ms | spring |
| Skeleton loading | opacity pulse | 1.5s | ease-in-out |
| Score count-up | countUp | 300ms | ease-out |
| Activity item stagger | slideInUp | 200ms + 50ms×i | ease-out |
