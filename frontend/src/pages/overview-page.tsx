import { PageHeader } from '@/components/layout/page-header'
import { CorridorsTable } from '@/components/overview/corridors-table'
import { DatasetStatusCard } from '@/components/overview/dataset-status-card'
import { RecordCounts } from '@/components/overview/record-counts'
import { ErrorState } from '@/components/ui/states'
import { useHealth } from '@/hooks/use-api'

export function OverviewPage() {
  const { data, error, isLoading } = useHealth()

  return (
    <>
      <PageHeader
        eyebrow="Overview"
        title="Corridor planning workspace"
        description={
          data?.planning_tool_disclaimer ??
          'Identify pedestrian-exposed village stretches and plan direction-specific alert zones.'
        }
      />
      {error ? <ErrorState error={error} title="Health check failed" /> : null}
      <RecordCounts counts={data?.database_counts} isLoading={isLoading} />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <CorridorsTable />
        </div>
        <DatasetStatusCard health={data} isLoading={isLoading} />
      </div>
    </>
  )
}
