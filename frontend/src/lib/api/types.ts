/**
 * Response types mirrored from planner/views.py and planner/services/*.py.
 * Keep these in lockstep with the Django backend; field names are the backend's own.
 */

export type GeoJSONPosition = [number, number] | number[]

export interface GeoJSONLineString {
  type: 'LineString'
  coordinates: GeoJSONPosition[]
}

export interface GeoJSONGeometry {
  type: string
  coordinates: unknown
}

export type Direction = 'forward' | 'reverse'
export type SectionClass = 'pedestrian-exposed' | 'junction-only' | (string & {})

export interface ApiErrorBody {
  error: string
}

/* GET /api/health/ */
export interface HealthResponse {
  status: string
  application: string
  planning_tool_disclaimer: string
  dataset_status: {
    osm_cache_present: boolean
    osm_cache_file: string
    osm_attribution: string
  }
  database_counts: {
    corridors: number
    sections: number
    simulated_trips: number
    alert_zones: number
  }
  config_snapshot_hash: string
}

/* GET /api/corridors/ */
export interface CorridorListItem {
  id: number
  name: string
  ref: string
  length_m: number
  length_km: number
  utm_epsg: number
  source_osm_ids: number[]
  dual_carriageway_note: string
  sections_count: number
  simulated_trips_count: number
  alert_zones_count: number
  centreline_geojson: GeoJSONLineString
  osm_attribution: string
  created_at: string
}

export interface CorridorsListResponse {
  corridors: CorridorListItem[]
  count: number
}

/* POST /api/corridors/build/ */
export interface BuildCorridorRequest {
  name?: string
  ref?: string
}

export interface BuildCorridorResponse {
  corridor: {
    id: number
    name: string
    ref: string
    length_m: number
    utm_epsg: number
    source_osm_ids: number[]
    dual_carriageway_note: string
    osm_attribution: string
  }
  sections_count: number
  data_source_flag: string
}

/* Shared: planner/services/priority.py compute_priority_for_section */
export interface PriorityBreakdown {
  exposure_score: number
  exposure_component: number
  reference_speed_kmh: number
  observed_mean_kmh: number | null
  observed_p85_kmh: number | null
  speed_gap_kmh: number | null
  speed_gap_factor: number
  time_window_weight: number
  final_score: number
  data_source_flag: string
  speed_sample_flag: string
  n_passes: number
  n_observations: number
  simulated_contribution: boolean
  simulated_note?: string
}

export type FeatureCounts = Partial<
  Record<
    | 'buildings'
    | 'bus_stops'
    | 'schools'
    | 'markets_shops'
    | 'crossings'
    | 'junctions'
    | 'service_roads',
    number
  >
> &
  Record<string, number>

/* GET /api/corridors/:id/sections/ */
export interface RoadSection {
  id: number
  section_code: string
  name: string
  start_m: number
  end_m: number
  length_m: number
  class: SectionClass
  exposure_score: number
  features: FeatureCounts
  reference_speed: number
  reference_speed_note: string
  geometry: GeoJSONGeometry
  priority_score: number
  priority_rank: number
  priority_breakdown: PriorityBreakdown | Record<string, never>
  data_quality_flags: string[]
}

export interface CorridorSectionsResponse {
  corridor_id: number
  corridor_name: string
  data_source_indicator: string
  osm_attribution: string
  sections: RoadSection[]
  count: number
}

/* POST /api/trips/simulate/ */
export interface SimulateTripsRequest {
  corridor_id?: number
  seed?: number
  /** 1–50, enforced by the backend */
  count?: number
  speed_profile?: Record<string, unknown>
}

export interface SimulatedTripSummary {
  id: number
  seed: number
  direction: Direction
  source: string
  points_count: number
}

export interface SimulateTripsResponse {
  corridor_id: number
  source: 'simulated'
  data_source_label: string
  seed: number
  count: number
  trip_ids: number[]
  trips: SimulatedTripSummary[]
}

/* planner/services/trips.py aggregate_section_speed_stats */
export interface SectionSpeedAggregate {
  n_passes: number
  n_observations: number
  p85_kmh: number | null
  mean_kmh: number | null
  median_kmh: number | null
  min_kmh: number | null
  max_kmh: number | null
  data_source: string
  flag: string
}

/* GET /api/trips/:id/passes/ */
export interface TripPass {
  section_id: string
  section_name: string
  direction: Direction
  entry_speed_kmh: number
  mean_speed_kmh: number
  median_speed_kmh: number
  min_speed_kmh: number
  max_speed_kmh: number
  n_observations: number
  n_passes: number
  entry_timestamp: string
  source: 'simulated'
  section_aggregate: SectionSpeedAggregate
}

export interface TripPassesResponse {
  trip_id: number
  corridor_id: number
  direction: Direction
  source: 'simulated'
  data_source_label: string
  passes: TripPass[]
  count: number
}

/* GET /api/trips/:id/replay/?time_shift=HH:MM */
export interface ReplayEvent {
  zone_id: number
  section_id: string
  section_name: string
  direction: Direction
  first_lead_in_entry: {
    chainage_m: number
    timestamp: string
    speed_kmh: number
    source: 'simulated'
  }
  active_window: string
  active_window_met: boolean
  suppressed: boolean
  alert_event: {
    fired: boolean
    reason: string
    timestamp: string | null
    reference_speed_kmh: number
    message_en: string | null
    message_hi: string | null
  }
  speed_at_alert_kmh: number | null
  speed_at_section_entry_kmh: number | null
  min_speed_inside_section_kmh: number | null
  data_source: 'SIMULATED'
  time_shift_flag?: string
}

export interface TripReplayResponse {
  trip_id: number
  corridor_id: number
  direction: Direction
  seed: number
  source: 'simulated'
  data_source_label: string
  time_shifted: boolean
  requested_time_shift: string | null
  events_count: number
  alerts_fired_count: number
  events: ReplayEvent[]
  demo_notice?: string
}

/* GET /api/zones/?corridor=:id */
export interface ZoneEvidence {
  section_code: string
  start_m: number
  end_m: number
  length_m: number
  section_class: SectionClass
  exposure_score: number
  features: FeatureCounts
  priority_breakdown: PriorityBreakdown | Record<string, never>
}

export interface AlertZone {
  id: number
  section_id: string
  section_name: string
  direction: Direction
  lead_in_distance_m: number
  lead_in_start_m: number
  lead_in_location: GeoJSONGeometry
  geofence_polygon: GeoJSONGeometry
  active_hours: string
  message_en: string
  message_hi: string
  reference_speed_kmh: number
  priority_score: number
  priority_rank: number
  repeat_alert_suppression_minutes: number
  evidence_fields: ZoneEvidence
  data_quality_flags: string[]
  generated_at: string
  config_snapshot_hash: string
}

export interface ZonesListResponse {
  corridor_id: number
  schema: string
  schema_note: string
  data_source_indicator: string
  osm_attribution: string
  zones: AlertZone[]
  count: number
}

/* GET /api/quality/:corridor_id/ */
export interface QualityReport {
  corridor_id: number
  corridor_name: string
  corridor_ref: string
  corridor_length_m: number
  corridor_length_km: number
  utm_epsg: number
  number_of_sections: number
  building_count_per_section: {
    section_id: string
    name: string
    start_m: number
    end_m: number
    building_count: number
  }[]
  sections_with_missing_mapped_features: {
    section_id: string
    name: string
    missing_mapped_features: string[]
    note: string
  }[]
  zero_mapped_building_stretches_exceeding_1km: {
    start_m: number
    end_m: number
    length_m: number
  }[]
  number_of_simulated_trips: number
  number_of_simulated_trace_points: number
  source_labels: {
    map_data: string
    trip_data: 'SIMULATED' | 'NONE'
    real_gpx_trips_present: boolean
  }
  dual_carriageway_note: string
  limitations: string[]
}
