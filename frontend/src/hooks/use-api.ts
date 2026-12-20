import useSWR from 'swr'
import { apiRequest, type ApiError } from '@/lib/api/client'
import { apiPaths } from '@/lib/api/endpoints'
import type {
  CorridorSectionsResponse,
  CorridorsListResponse,
  HealthResponse,
  QualityReport,
  TripPassesResponse,
  TripReplayResponse,
  ZonesListResponse,
} from '@/lib/api/types'

const fetcher = <T>(path: string) => apiRequest<T>(path)

function useApi<T>(path: string | null) {
  return useSWR<T, ApiError>(path, fetcher<T>, { revalidateOnFocus: false })
}

export const useHealth = () => useApi<HealthResponse>(apiPaths.health())
export const useCorridors = () => useApi<CorridorsListResponse>(apiPaths.corridors())
export const useCorridorSections = (corridorId: number | null) =>
  useApi<CorridorSectionsResponse>(corridorId ? apiPaths.corridorSections(corridorId) : null)
export const useZones = (corridorId: number | null) =>
  useApi<ZonesListResponse>(corridorId ? apiPaths.zones(corridorId) : null)
export const useQualityReport = (corridorId: number | null) =>
  useApi<QualityReport>(corridorId ? apiPaths.quality(corridorId) : null)
export const useTripPasses = (tripId: number | null) =>
  useApi<TripPassesResponse>(tripId ? apiPaths.tripPasses(tripId) : null)
export const useTripReplay = (tripId: number | null, timeShift?: string) =>
  useApi<TripReplayResponse>(tripId ? apiPaths.tripReplay(tripId, timeShift) : null)
