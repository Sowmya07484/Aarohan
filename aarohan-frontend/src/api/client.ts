import type {
  BuildCorridorResponse,
  CorridorsListResponse,
  CorridorSectionsResponse,
  HealthResponse,
  QualityReportResponse,
  SimulateTripsResponse,
  TripPassesResponse,
  TripReplayResponse,
  ZonesListResponse,
} from '../types/api';

const RAW_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
export const API_BASE_URL = RAW_BASE.replace(/\/+$/, '');

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  const text = await res.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = null;
    }
  }

  if (!res.ok) {
    const errMsg =
      parsed && typeof parsed === 'object' && 'error' in parsed
        ? String((parsed as { error: unknown }).error)
        : `Request failed (${res.status})`;
    throw new ApiError(errMsg, res.status);
  }

  return parsed as T;
}

export const api = {
  getHealth: () => requestJson<HealthResponse>('/api/health/'),

  listCorridors: () => requestJson<CorridorsListResponse>('/api/corridors/'),

  buildCorridor: (payload?: { name?: string; ref?: string }) =>
    requestJson<BuildCorridorResponse>('/api/corridors/build/', {
      method: 'POST',
      body: JSON.stringify(payload ?? {}),
    }),

  getCorridorSections: (corridorId: number) =>
    requestJson<CorridorSectionsResponse>(`/api/corridors/${corridorId}/sections/`),

  getZones: (corridorId: number) =>
    requestJson<ZonesListResponse>(`/api/zones/?corridor=${corridorId}`),

  getQualityReport: (corridorId: number) =>
    requestJson<QualityReportResponse>(`/api/quality/${corridorId}/`),

  simulateTrips: (payload: { corridor_id: number; seed?: number; count?: number }) =>
    requestJson<SimulateTripsResponse>('/api/trips/simulate/', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getTripPasses: (tripId: number) =>
    requestJson<TripPassesResponse>(`/api/trips/${tripId}/passes/`),

  getTripReplay: (tripId: number, timeShift?: string) => {
    const qs = timeShift ? `?time_shift=${encodeURIComponent(timeShift)}` : '';
    return requestJson<TripReplayResponse>(`/api/trips/${tripId}/replay/${qs}`);
  },

  getExportGeoJsonUrl: (corridorId: number) =>
    `${API_BASE_URL}/api/export/zones.geojson?corridor=${corridorId}`,

  getExportCsvUrl: (corridorId: number) =>
    `${API_BASE_URL}/api/export/zones.csv?corridor=${corridorId}`,
};
