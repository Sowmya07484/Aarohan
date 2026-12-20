import { TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'
import type { ApiError } from '@/lib/api/client'
import { cn } from '@/lib/utils'

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn('animate-pulse rounded-sm bg-muted', className)} />
}

export function ErrorState({ error, title }: { error: ApiError | Error; title?: string }) {
  const status = 'status' in error ? (error as ApiError).status : undefined
  return (
    <div role="alert" className="flex items-start gap-3 rounded-md border border-accent bg-surface p-4">
      <TriangleAlert className="mt-0.5 size-4 shrink-0 text-foreground" aria-hidden="true" />
      <div className="flex flex-col gap-1">
        <p className="text-sm font-semibold">{title ?? 'Request failed'}</p>
        <p className="text-sm leading-relaxed text-muted-foreground">
          {error.message}
          {status ? <span className="font-mono"> (HTTP {status})</span> : null}
        </p>
      </div>
    </div>
  )
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string
  description: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="flex flex-col items-start gap-2 rounded-md border border-dashed p-6">
      <p className="text-sm font-semibold">{title}</p>
      <div className="text-sm leading-relaxed text-muted-foreground">{description}</div>
      {action}
    </div>
  )
}
