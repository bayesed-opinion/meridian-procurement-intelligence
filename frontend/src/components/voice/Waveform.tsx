export function Waveform({ bars = 6 }: { bars?: number }) {
  return (
    <div className="flex h-5 items-center gap-0.5">
      {Array.from({ length: bars }).map((_, i) => (
        <span
          key={i}
          className="w-0.5 rounded-full bg-accent-blue"
          style={{
            height: '22%',
            animation: `waveform 1s ease-in-out ${i * 0.1}s infinite`,
          }}
        />
      ))}
      <style>{`
        @keyframes waveform {
          0%, 100% { height: 22%; }
          50% { height: 95%; }
        }
      `}</style>
    </div>
  )
}
