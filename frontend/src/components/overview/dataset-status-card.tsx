import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/states'
import type { HealthResponse } from '@/lib/api/types'

export function DatasetStatusCard({
  health,
  isLoading,
}: {
  health?: HealthResponse
  isLoading: boolean
}) {
  const cachePresent = health?.dataset_status.osm_cache_present

  return (
    <Card>
      <CardHeader>
        <CardTitle>OSM dataset</CardTitle>
        <CardDescription>Corridors are built from a cached OpenStreetMap extract.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {isLoading || !health ? (
          <Skeleton className="h-16 w-full" />
        ) : (
          <>
            <div className="flex items-center justify-between gap-2">
              <span className="text-sm">Cache file</span>
              <Badge variant={cachePresent ? 'ink' : 'alert'}>
                {cachePresent ? 'Present' : 'Missing'}
              </Badge>
            </div>
            <p className="font-mono text-xs break-all text-muted-foreground">
              {health.dataset_status.osm_cache_file}
            </p>
            {!cachePresent ? (
              <p className="text-sm leading-relaxed text-muted-foreground">
                Corridor builds will fail until an Overpass JSON extract is placed at this path.
              </p>
            ) : null}
            <p className="border-t pt-3 text-xs text-muted-foreground">
              {health.dataset_status.osm_attribution}
            </p>
          </>
        )}
      </CardContent>
    </Card>
  )
}
