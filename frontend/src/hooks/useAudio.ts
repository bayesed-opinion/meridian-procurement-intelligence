import { useRef } from 'react'

export function useAudio() {
  const audioRef = useRef<HTMLAudioElement | null>(null)

  function play(url: string, onEnd?: () => void) {
    stop()
    const audio = new Audio(url)
    audio.onended = () => onEnd?.()
    audio.onerror = () => onEnd?.()
    audioRef.current = audio
    void audio.play()
  }

  function stop() {
    audioRef.current?.pause()
    audioRef.current = null
  }

  return { play, stop }
}
