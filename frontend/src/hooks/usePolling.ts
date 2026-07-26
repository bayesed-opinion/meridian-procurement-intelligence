import { useEffect, useRef, useState } from 'react'

export function usePolling<T>(
  fn: () => Promise<T>,
  {
    intervalMs = 1500,
    enabled = true,
  }: { intervalMs?: number; enabled?: boolean } = {}
) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<Error | null>(null)
  const fnRef = useRef(fn)
  fnRef.current = fn

  useEffect(() => {
    if (!enabled) return
    let cancelled = false
    let timer: ReturnType<typeof setTimeout>

    async function tick() {
      try {
        const result = await fnRef.current()
        if (!cancelled) setData(result)
      } catch (err) {
        if (!cancelled) setError(err as Error)
      }
      if (!cancelled) timer = setTimeout(tick, intervalMs)
    }

    tick()
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [enabled, intervalMs])

  return { data, error }
}
