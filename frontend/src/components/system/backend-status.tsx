import { useHealth } from '@/hooks/use-api'
import { cn } from '@/lib/utils'

export function BackendStatus() {
  const { data, error, isLoading } = useHealth()
  const online = data?.status === 'ok'
  const label = isLoading ? 'Connecting…' : online ? 'Backend online' : 'Backend unreachable'

  return (
    <div className="flex flex-col gap-1.5 rounded-md border p-3" aria-live="polite">
      <div className="flex items-center gap-2 text-xs font-medium">
        <span
          aria-hidden="true"
          className={cn(
            'size-2 rounded-full',
            isLoading ? 'bg-muted-foreground' : online ? 'bg-primary' : 'bg-accent',
          )}
        />
        {label}
      </div>
      {data ? (
        <p className="font-mono text-[11px] text-muted-foreground">
          config {data.config_snapshot_hash.slice(0, 10)}
        </p>
      ) : error ? (
        <p className="text-[11px] leading-relaxed text-muted-foreground">{error.message}</p>
      ) : null}
    </div>
  )
}
