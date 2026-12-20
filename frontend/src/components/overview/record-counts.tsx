import { Skeleton } from '@/components/ui/states'
import type { HealthResponse } from '@/lib/api/types'
import { formatCount } from '@/lib/utils'

const fields: { key: keyof HealthResponse['database_counts']; label: string }[] = [
  { key: 'corridors', label: 'Corridors' },
  { key: 'sections', label: 'Road sections' },
  { key: 'alert_zones', label: 'Alert zones' },
  { key: 'simulated_trips', label: 'Simulated trips' },
]

export function RecordCounts({
  counts,
  isLoading,
}: {
  counts?: HealthResponse['database_counts']
  isLoading: boolean
}) {
  return (
    <section aria-labelledby="record-counts-heading" className="flex flex-col gap-3">
      <h2 id="record-counts-heading" className="text-sm font-semibold">
        Stored records
      </h2>
      <dl className="grid grid-cols-2 overflow-hidden rounded-lg border bg-surface md:grid-cols-4">
        {fields.map(({ key, label }, i) => (
          <div
            key={key}
            className={`flex flex-col gap-1 px-5 py-4 ${i > 0 ? 'border-l' : ''} ${i >= 2 ? 'border-t md:border-t-0' : ''} ${i === 2 ? 'border-l-0 md:border-l' : ''}`}
          >
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="font-mono text-2xl font-medium">
              {isLoading || !counts ? <Skeleton className="h-8 w-12" /> : formatCount(counts[key])}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
