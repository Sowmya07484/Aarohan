import { NavLink, Outlet } from 'react-router'
import { BackendStatus } from '@/components/system/backend-status'
import { cn } from '@/lib/utils'
import { navItems } from './nav-items'

function Brand() {
  return (
    <div className="flex items-center gap-2.5">
      <span
        aria-hidden="true"
        className="flex size-8 items-center justify-center rounded-sm bg-accent font-mono text-sm font-semibold text-accent-foreground"
      >
        A
      </span>
      <div className="flex flex-col leading-tight">
        <span className="text-sm font-semibold tracking-tight">Aarohan</span>
        <span className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
          Alert-zone planner
        </span>
      </div>
    </div>
  )
}

export function AppShell() {
  return (
    <div className="flex min-h-dvh flex-col md:flex-row">
      <aside className="flex flex-col gap-6 border-b bg-surface px-4 py-4 md:sticky md:top-0 md:h-dvh md:w-60 md:shrink-0 md:border-r md:border-b-0 md:py-6">
        <Brand />
        <nav aria-label="Primary">
          <ul className="flex gap-1 overflow-x-auto md:flex-col">
            {navItems.map(({ to, label, icon: Icon, end }) => (
              <li key={to}>
                <NavLink
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2.5 rounded-md px-3 py-2 text-sm whitespace-nowrap transition-colors',
                      isActive
                        ? 'bg-primary text-primary-foreground'
                        : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                    )
                  }
                >
                  <Icon className="size-4" aria-hidden="true" />
                  {label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="mt-auto hidden md:block">
          <BackendStatus />
        </div>
      </aside>
      <main className="flex-1 px-4 py-6 md:px-10 md:py-10">
        <div className="mx-auto flex max-w-6xl flex-col gap-8">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
