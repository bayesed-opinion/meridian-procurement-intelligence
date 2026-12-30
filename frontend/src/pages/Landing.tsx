import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, useAnimation, useInView } from 'framer-motion'
import { ArrowRight, ShieldCheck, Activity, Globe, BrainCircuit, ChevronRight, Sun, Moon } from 'lucide-react'
import { useTheme } from '@/context/ThemeContext'

// High-Performance WebGL/Canvas Grid Trail Effect
function GridTrailCanvas() {
  const { theme } = useTheme()
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let width = window.innerWidth
    let height = window.innerHeight
    
    // Config
    const GRID_SIZE = 60
    const TRAIL_LENGTH = 0.94 // Fade out factor
    
    // Grid cells state
    const cols = Math.ceil(width / GRID_SIZE) + 1
    const rows = Math.ceil(height / GRID_SIZE) + 1
    let cells = new Float32Array(cols * rows)
    const pointer = { x: -1000, y: -1000, active: false }

    const setSize = () => {
      width = window.innerWidth
      height = window.innerHeight
      canvas.width = width * window.devicePixelRatio
      canvas.height = height * window.devicePixelRatio
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
      
      const newCols = Math.ceil(width / GRID_SIZE) + 1
      const newRows = Math.ceil(height / GRID_SIZE) + 1
      cells = new Float32Array(newCols * newRows)
    }

    setSize()
    window.addEventListener('resize', setSize)

    const onMove = (e: MouseEvent | TouchEvent) => {
      const clientX = 'touches' in e ? e.touches[0].clientX : e.clientX
      const clientY = 'touches' in e ? e.touches[0].clientY : e.clientY
      pointer.x = clientX
      pointer.y = clientY
      pointer.active = true
    }

    const onLeave = () => { pointer.active = false }

    window.addEventListener('mousemove', onMove)
    window.addEventListener('touchmove', onMove)
    window.addEventListener('mouseout', onLeave)

    let reqId: number

    const render = () => {
      ctx.clearRect(0, 0, width, height)

      const c = Math.ceil(width / GRID_SIZE) + 1
      const r = Math.ceil(height / GRID_SIZE) + 1

      // Interaction radius
      if (pointer.active) {
        const pCol = Math.floor(pointer.x / GRID_SIZE)
        const pRow = Math.floor(pointer.y / GRID_SIZE)
        
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            const col = pCol + dx
            const row = pRow + dy
            if (col >= 0 && col < c && row >= 0 && row < r) {
              const idx = row * c + col
              const dist = Math.sqrt(dx*dx + dy*dy)
              const intensity = 1 - Math.min(dist * 0.4, 1)
              cells[idx] = Math.max(cells[idx], intensity)
            }
          }
        }
      }

      // Draw Grid & Trails
      ctx.lineWidth = 1
      
      const isLight = theme === 'light'

      for (let row = 0; row < r; row++) {
        for (let col = 0; col < c; col++) {
          const idx = row * c + col
          const glow = cells[idx]
          
          if (glow > 0.01) {
            ctx.fillStyle = isLight ? `rgba(6, 182, 212, ${glow * 0.1})` : `rgba(6, 182, 212, ${glow * 0.15})` // Cyan glow cell
            ctx.fillRect(col * GRID_SIZE, row * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            
            // Draw crosshairs at corners for high-tech feel
            ctx.strokeStyle = isLight ? `rgba(6, 182, 212, ${glow * 0.5})` : `rgba(34, 211, 238, ${glow * 0.8})`
            ctx.beginPath()
            ctx.moveTo(col * GRID_SIZE - 4, row * GRID_SIZE)
            ctx.lineTo(col * GRID_SIZE + 4, row * GRID_SIZE)
            ctx.moveTo(col * GRID_SIZE, row * GRID_SIZE - 4)
            ctx.lineTo(col * GRID_SIZE, row * GRID_SIZE + 4)
            ctx.stroke()
          }

          // Fade out
          cells[idx] *= TRAIL_LENGTH
        }
      }

      // Draw base grid lines very faintly
      ctx.strokeStyle = isLight ? 'rgba(0, 0, 0, 0.04)' : 'rgba(255, 255, 255, 0.02)'
      ctx.beginPath()
      for (let x = 0; x <= width; x += GRID_SIZE) {
        ctx.moveTo(x, 0)
        ctx.lineTo(x, height)
      }
      for (let y = 0; y <= height; y += GRID_SIZE) {
        ctx.moveTo(0, y)
        ctx.lineTo(width, y)
      }
      ctx.stroke()

      reqId = requestAnimationFrame(render)
    }

    render()

    return () => {
      window.removeEventListener('resize', setSize)
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('touchmove', onMove)
      window.removeEventListener('mouseout', onLeave)
      cancelAnimationFrame(reqId)
    }
  }, [theme])

  return (
    // fixed, not absolute: the canvas's drawing buffer is sized to
    // window.innerWidth/innerHeight (viewport), and pointer tracking below
    // uses clientX/clientY (also viewport-relative) with no scroll-offset
    // correction. With `absolute` (page-relative positioning) those two
    // coordinate spaces only agree at scrollY=0 -- scroll down at all (this
    // page has content below the fold) and the tile glow drifts away from
    // the actual cursor. `fixed` keeps both viewport-relative, so they
    // always agree regardless of scroll position.
    <canvas
      ref={canvasRef}
      className="fixed inset-0 z-0 h-full w-full pointer-events-none"
    />
  )
}

function Reveal({ children, delay = 0, width = "100%" }: { children: React.ReactNode, delay?: number, width?: "fit-content" | "100%" }) {
  const ref = useRef(null)
  const isInView = useInView(ref, { once: true, margin: "-50px" })
  const mainControls = useAnimation()

  useEffect(() => {
    if (isInView) {
      mainControls.start("visible")
    }
  }, [isInView, mainControls])

  return (
    <div ref={ref} style={{ position: "relative", width, overflow: "hidden" }}>
      <motion.div
        variants={{
          hidden: { opacity: 0, y: 75, filter: "blur(10px)" },
          visible: { opacity: 1, y: 0, filter: "blur(0px)" },
        }}
        initial="hidden"
        animate={mainControls}
        transition={{ duration: 0.6, delay, type: "spring", bounce: 0.2 }}
      >
        {children}
      </motion.div>
    </div>
  )
}

// Reveal (above) gates its animation behind useInView -- correct for the
// feature cards further down, which genuinely start below the fold, but
// wrong for the hero title/subtitle/buttons: those are always already in
// the viewport at load, so the "entering the viewport" transition
// useInView listens for may never fire, leaving them stuck at Reveal's
// hidden state (invisible, blurred, translated down) permanently -- this
// is what was actually causing the hero to look shifted/misplaced.
// HeroReveal plays the same fade/blur/slide-up animation unconditionally
// on mount instead of waiting on visibility, which is reliable for
// above-the-fold content regardless of viewport quirks.
function HeroReveal({ children, delay = 0 }: { children: React.ReactNode, delay?: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30, filter: "blur(6px)" }}
      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      transition={{ duration: 0.6, delay, type: "spring", bounce: 0.2 }}
    >
      {children}
    </motion.div>
  )
}

export default function Landing() {
  const navigate = useNavigate()
  const { theme, toggleTheme } = useTheme()

  // body has a global `overflow: hidden` (index.css) that the app shell
  // relies on -- its own <main> scrolls internally instead, so the page
  // itself is never meant to scroll. Landing isn't the app shell though:
  // it's a plain page whose feature-card section is genuinely below the
  // fold by design, and with body scroll disabled there was no way to
  // reach it at all. Scoped to this page only (restored on unmount) so the
  // dashboard/etc. keep their existing fixed-viewport layout unchanged.
  useEffect(() => {
    const prev = document.body.style.overflow
    document.body.style.overflow = 'auto'
    return () => {
      document.body.style.overflow = prev
    }
  }, [])

  return (
    <div className="relative min-h-screen w-full bg-[var(--bg-primary)] text-[var(--text-primary)] overflow-hidden font-sans selection:bg-cyan-500/30 transition-colors duration-300">
      <GridTrailCanvas />
      
      {/* Background Orbs */}
      <div className="absolute top-[-10%] left-[-10%] h-[500px] w-[500px] rounded-full bg-cyan-600/15 dark:bg-cyan-600/15 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] h-[600px] w-[600px] rounded-full bg-purple-600/15 dark:bg-purple-600/15 blur-[150px] pointer-events-none" />

      {/* Navigation */}
      <nav className="relative z-10 w-full max-w-7xl mx-auto px-6 py-6 flex items-center justify-between border-b border-[var(--border)]">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/20 border border-cyan-500/40 shadow-[0_0_15px_rgba(6,182,212,0.3)]">
            <BrainCircuit size={18} className="text-cyan-600 dark:text-cyan-400" />
          </div>
          <span className="text-lg font-bold tracking-tight text-[var(--text-primary)] bg-clip-text">
            Meridian
          </span>
        </div>
        <div className="flex items-center gap-4">
          <button 
            onClick={toggleTheme} 
            className="p-2 rounded-full border border-[var(--border)] text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] transition-colors"
          >
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button
            onClick={() => navigate('/dashboard')}
            className="group relative inline-flex h-9 items-center justify-center overflow-hidden rounded-full bg-cyan-500/10 px-5 font-medium text-cyan-600 dark:text-cyan-300 transition-all border border-cyan-500/30 hover:bg-cyan-500/20 hover:shadow-[0_0_20px_rgba(6,182,212,0.4)]"
          >
            <span className="mr-2">Enter App</span>
            <ChevronRight size={14} className="group-hover:translate-x-1 transition-transform" />
          </button>
        </div>
      </nav>

      <main className="relative z-10 w-full max-w-7xl mx-auto px-6 pt-10 pb-24 flex flex-col items-center text-center">

        {/* Top Badge */}
        <motion.div
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="mb-6 inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-4 py-1.5 text-sm font-medium text-cyan-600 dark:text-cyan-300 shadow-[0_0_20px_rgba(6,182,212,0.15)] backdrop-blur-md"
        >
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-cyan-500 dark:bg-cyan-400 opacity-75"></span>
            <span className="relative inline-flex h-2 w-2 rounded-full bg-cyan-600 dark:bg-cyan-500"></span>
          </span>
          Autonomous Governance v1.0 Live
        </motion.div>

        {/* Hero Typography */}
        <HeroReveal delay={0.2}>
          <h1 className="max-w-5xl text-4xl md:text-6xl lg:text-7xl font-extrabold tracking-tighter text-transparent bg-clip-text bg-gradient-to-br from-slate-900 via-slate-700 to-slate-500 dark:from-white dark:via-slate-100 dark:to-slate-400 pb-2">
            Procurement Intelligence,
            <br />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-600 via-blue-600 to-purple-600 dark:from-cyan-400 dark:via-blue-500 dark:to-purple-500 pb-4 inline-block">
              Engineered for Speed.
            </span>
          </h1>
        </HeroReveal>

        <HeroReveal delay={0.3}>
          <p className="mt-5 max-w-2xl text-base md:text-lg leading-relaxed text-[var(--text-secondary)] font-medium">
            Meridian combines multi-tier LLM risk engines, real-time telemetry, and predictive ghost PO networks to secure your enterprise supply chain before you even sign.
          </p>
        </HeroReveal>

        <HeroReveal delay={0.4}>
          <div className="mt-8 flex flex-col sm:flex-row items-center gap-4">
            <button
              onClick={() => navigate('/dashboard')}
              className="group relative inline-flex h-14 items-center justify-center overflow-hidden rounded-full bg-[var(--text-primary)] px-8 font-semibold text-[var(--bg-primary)] transition-all hover:scale-105 hover:opacity-90 shadow-lg"
            >
              <span className="mr-2">Launch Dashboard</span>
              <ArrowRight size={18} className="group-hover:translate-x-1 transition-transform" />
            </button>
            <button
              onClick={() => navigate('/upload')}
              className="inline-flex h-14 items-center justify-center rounded-full border border-[var(--border)] bg-white/5 px-8 font-semibold text-[var(--text-primary)] transition-all hover:bg-black/5 dark:hover:bg-white/10 backdrop-blur-md"
            >
              Upload Contract
            </button>
          </div>
        </HeroReveal>

        {/* Feature Grid / Cards */}
        <div className="mt-32 grid grid-cols-1 md:grid-cols-3 gap-6 w-full max-w-5xl mx-auto text-left">
          
          <Reveal delay={0.5}>
            <div className="group relative overflow-hidden rounded-3xl border border-[var(--border)] bg-[var(--bg-surface)] p-8 backdrop-blur-sm transition-all hover:border-cyan-500/50 shadow-sm hover:shadow-md">
              <div className="absolute inset-0 bg-gradient-to-b from-cyan-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <ShieldCheck className="mb-6 h-10 w-10 text-cyan-600 dark:text-cyan-400" />
              <h3 className="mb-3 text-xl font-bold text-[var(--text-primary)] tracking-tight">Pre-Signature Defense</h3>
              <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
                AI analyzes high-stakes enterprise contracts clause by clause, identifying hidden risks, unbounded liabilities, and pricing traps in seconds.
              </p>
            </div>
          </Reveal>

          <Reveal delay={0.6}>
            <div className="group relative overflow-hidden rounded-3xl border border-[var(--border)] bg-[var(--bg-surface)] p-8 backdrop-blur-sm transition-all hover:border-purple-500/50 shadow-sm hover:shadow-md">
              <div className="absolute inset-0 bg-gradient-to-b from-purple-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <Activity className="mb-6 h-10 w-10 text-purple-600 dark:text-purple-400" />
              <h3 className="mb-3 text-xl font-bold text-[var(--text-primary)] tracking-tight">Ghost PO Detection</h3>
              <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
                Autonomous reconciliation engine flags anomalous orders, price drift, and ghost billing against existing MSAs instantly.
              </p>
            </div>
          </Reveal>

          <Reveal delay={0.7}>
            <div className="group relative overflow-hidden rounded-3xl border border-[var(--border)] bg-[var(--bg-surface)] p-8 backdrop-blur-sm transition-all hover:border-emerald-500/50 shadow-sm hover:shadow-md">
              <div className="absolute inset-0 bg-gradient-to-b from-emerald-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <Globe className="mb-6 h-10 w-10 text-emerald-600 dark:text-emerald-400" />
              <h3 className="mb-3 text-xl font-bold text-[var(--text-primary)] tracking-tight">Collusion Networks</h3>
              <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
                Graph-based algorithms identify bid-rigging rings and suspicious vendor connections using IP, metadata, and cross-tender behavior.
              </p>
            </div>
          </Reveal>

        </div>
      </main>
    </div>
  )
}
