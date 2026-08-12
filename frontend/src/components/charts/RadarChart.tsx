import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart as RechartsRadarChart,
  ResponsiveContainer,
  Tooltip,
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
    <div className="w-full">
      <div className="mono mb-1 text-center text-[10.5px] uppercase tracking-wider text-text-muted">
        Score per criterion (0&ndash;2 each) &middot; drag the sliders below to reshape the leader&rsquo;s line live
      </div>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <RechartsRadarChart data={data} outerRadius="72%">
            <PolarGrid stroke="var(--border)" />
            <PolarAngleAxis
              dataKey="criterion"
              tick={{ fill: 'var(--text-secondary)', fontSize: 10.5 }}
            />
            <PolarRadiusAxis
              domain={[0, 2]}
              tickCount={3}
              tick={{ fill: 'var(--text-muted)', fontSize: 9 }}
              axisLine={false}
            />
            <Tooltip
              contentStyle={{
                background: 'var(--panel-bg)',
                border: '1px solid var(--border)',
                borderRadius: 8,
                fontSize: 11.5,
              }}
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
            <Legend
              wrapperStyle={{ fontSize: 11.5, paddingTop: 8 }}
              iconType="circle"
              iconSize={8}
            />
          </RechartsRadarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
