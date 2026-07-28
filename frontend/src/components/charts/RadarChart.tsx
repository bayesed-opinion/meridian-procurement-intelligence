import {
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart as RechartsRadarChart,
  ResponsiveContainer,
} from 'recharts'
import { CRITERION_LABELS } from '@/lib/constants'

interface RadarChartProps {
  vendors: {
    vendor_id: string
    vendor_name: string
    scores: Record<string, number>
  }[]
  colors: string[]
}

export function RadarChart({ vendors, colors }: RadarChartProps) {
  const criteria = Object.keys(vendors[0]?.scores ?? {})
  const data = criteria.map((criterion) => {
    const row: Record<string, string | number> = {
      criterion: CRITERION_LABELS[criterion] ?? criterion,
    }
    vendors.forEach((v) => {
      row[v.vendor_name] = v.scores[criterion]
    })
    return row
  })

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RechartsRadarChart data={data} outerRadius="75%">
          <PolarGrid stroke="var(--border)" />
          <PolarAngleAxis
            dataKey="criterion"
            tick={{ fill: 'var(--text-secondary)', fontSize: 10.5 }}
          />
          {vendors.map((v, i) => (
            <Radar
              key={v.vendor_id}
              name={v.vendor_name}
              dataKey={v.vendor_name}
              stroke={colors[i % colors.length]}
              fill={colors[i % colors.length]}
              fillOpacity={0.18}
              strokeWidth={1.5}
            />
          ))}
        </RechartsRadarChart>
      </ResponsiveContainer>
    </div>
  )
}
