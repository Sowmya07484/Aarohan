import { apiRequest, apiUrl } from './client'
import type {
  BuildCorridorRequest,
  BuildCorridorResponse,
  CorridorSectionsResponse,
  CorridorsListResponse,
  HealthResponse,
  QualityReport,
  SimulateTripsRequest,
  SimulateTripsResponse,
  TripPassesResponse,
  TripReplayResponse,
  ZonesListResponse,
} from './types'

/** Path builders double as SWR cache keys. */
export const apiPaths = {
  health: () => '/api/health/',
  corridors: () => '/api/corridors/',
  corridorSections: (corridorId: number) => `/api/corridors/${corridorId}/sections/`,
  tripPasses: (tripId: number) => `/api/trips/${tripId}/passes/`,
  tripReplay: (tripId: number, timeShift?: string) =>
    `/api/trips/${tripId}/replay/${timeShift ? `?time_shift=${encodeURIComponent(timeShift)}` : ''}`,
  zones: (corridorId?: number) => `/api/zones/${corridorId ? `?corridor=${corridorId}` : ''}`,
  quality: (corridorId: number) => `/api/quality/${corridorId}/`,
} as const

export const exportUrls = {
  zonesGeoJSON: (corridorId?: number) =>
    apiUrl(`/api/export/zones.geojson${corridorId ? `?corridor=${corridorId}` : ''}`),
  zonesCSV: (corridorId?: number) =>
    apiUrl(`/api/export/zones.csv${corridorId ? `?corridor=${corridorId}` : ''}`),
}

export const api = {
  health: () => apiRequest<HealthResponse>(apiPaths.health()),
  corridors: () => apiRequest<CorridorsListResponse>(apiPaths.corridors()),
  corridorSections: (corridorId: number) =>
    apiRequest<CorridorSectionsResponse>(apiPaths.corridorSections(corridorId)),
  buildCorridor: (body: BuildCorridorRequest = {}) =>
    apiRequest<BuildCorridorResponse>('/api/corridors/build/', { method: 'POST', body }),
  simulateTrips: (body: SimulateTripsRequest = {}) =>
    apiRequest<SimulateTripsResponse>('/api/trips/simulate/', { method: 'POST', body }),
  tripPasses: (tripId: number) => apiRequest<TripPassesResponse>(apiPaths.tripPasses(tripId)),
  tripReplay: (tripId: number, timeShift?: string) =>
    apiRequest<TripReplayResponse>(apiPaths.tripReplay(tripId, timeShift)),
  zones: (corridorId?: number) => apiRequest<ZonesListResponse>(apiPaths.zones(corridorId)),
  quality: (corridorId: number) => apiRequest<QualityReport>(apiPaths.quality(corridorId)),
}
