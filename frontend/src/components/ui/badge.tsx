import type { HTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

const variants = {
  neutral: 'bg-muted text-foreground',
  ink: 'bg-primary text-primary-foreground',
  alert: 'bg-accent text-accent-foreground',
  outline: 'border text-muted-foreground',
} as const

export function Badge({
  variant = 'neutral',
  className,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { variant?: keyof typeof variants }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-sm px-2 py-0.5 font-mono text-xs font-medium uppercase tracking-wide',
        variants[variant],
        className,
      )}
      {...props}
    />
  )
}
