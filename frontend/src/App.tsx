import { BrowserRouter, Route, Routes } from 'react-router'
import { AppShell } from '@/components/layout/app-shell'
import { OverviewPage } from '@/pages/overview-page'
import { PlannedPage } from '@/pages/planned-page'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route
            path="corridors"
            element={
              <PlannedPage
                eyebrow="Corridors"
                title="Corridors & ranked sections"
                description="Build corridors from the OSM cache and inspect priority-ranked village sections."
                endpoints={[
                  'GET  /api/corridors/',
                  'POST /api/corridors/build/',
                  'GET  /api/corridors/:id/sections/',
                ]}
              />
            }
          />
          <Route
            path="zones"
            element={
              <PlannedPage
                eyebrow="Alert zones"
                title="Direction-specific alert zones"
                description="Lead-in geofences, active hours, and bilingual messages per section."
                endpoints={[
                  'GET  /api/zones/?corridor=:id',
                  'GET  /api/export/zones.geojson?corridor=:id',
                  'GET  /api/export/zones.csv?corridor=:id',
                ]}
              />
            }
          />
          <Route
            path="trips"
            element={
              <PlannedPage
                eyebrow="Trip replay"
                title="Simulated trips & alert replay"
                description="Generate synthetic trips and replay them against alert zones."
                endpoints={[
                  'POST /api/trips/simulate/',
                  'GET  /api/trips/:id/passes/',
                  'GET  /api/trips/:id/replay/?time_shift=HH:MM',
                ]}
              />
            }
          />
          <Route
            path="quality"
            element={
              <PlannedPage
                eyebrow="Data quality"
                title="Coverage & limitations"
                description="OSM completeness, unmapped stretches, and data-source labels."
                endpoints={['GET  /api/quality/:corridor_id/']}
              />
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
