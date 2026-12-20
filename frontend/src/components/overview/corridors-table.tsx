import { Card, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState, ErrorState, Skeleton } from '@/components/ui/states'
import { useCorridors } from '@/hooks/use-api'
import { formatCount } from '@/lib/utils'

export function CorridorsTable() {
  const { data, error, isLoading } = useCorridors()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Corridors</CardTitle>
        <CardDescription>Built corridors, newest first.</CardDescription>
      </CardHeader>
      <div className="p-5">
        {error ? (
          <ErrorState error={error} title="Could not load corridors" />
        ) : isLoading || !data ? (
          <div className="flex flex-col gap-2">
            <Skeleton className="h-6 w-full" />
            <Skeleton className="h-6 w-full" />
          </div>
        ) : data.count === 0 ? (
          <EmptyState
            title="No corridors built yet"
            description="Build a corridor from the cached OSM extract to identify village-exposed sections."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-muted-foreground">
                <tr className="border-b">
                  <th scope="col" className="py-2 pr-4 font-medium">Corridor</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Length</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Sections</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Zones</th>
                  <th scope="col" className="py-2 font-medium">Sim. trips</th>
                </tr>
              </thead>
              <tbody className="font-mono">
                {data.corridors.map((c) => (
                  <tr key={c.id} className="border-b last:border-b-0">
                    <td className="py-2.5 pr-4 font-sans">
                      <span className="font-medium">{c.name}</span>{' '}
                      <span className="text-muted-foreground">{c.ref}</span>
                    </td>
                    <td className="py-2.5 pr-4">{c.length_km.toFixed(2)} km</td>
                    <td className="py-2.5 pr-4">{formatCount(c.sections_count)}</td>
                    <td className="py-2.5 pr-4">{formatCount(c.alert_zones_count)}</td>
                    <td className="py-2.5">{formatCount(c.simulated_trips_count)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Card>
  )
}
