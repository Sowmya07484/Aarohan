import { PageHeader } from '@/components/layout/page-header'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export interface PlannedPageProps {
  eyebrow: string
  title: string
  description: string
  endpoints: string[]
}

/** Route scaffold: lists the backend endpoints this screen will consume once implemented. */
export function PlannedPage({ eyebrow, title, description, endpoints }: PlannedPageProps) {
  return (
    <>
      <PageHeader eyebrow={eyebrow} title={title} description={description} />
      <Card>
        <CardHeader>
          <CardTitle>Backend endpoints for this screen</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="flex flex-col gap-2 font-mono text-sm">
            {endpoints.map((e) => (
              <li key={e} className="text-muted-foreground">
                {e}
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </>
  )
}
