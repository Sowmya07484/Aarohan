export interface GeoJsonLineString {
  type: 'LineString';
  coordinates: [number, number][];
}

export interface GeoJsonPoint {
  type: 'Point';
  coordinates: [number, number];
}

export interface GeoJsonPolygon {
  type: 'Polygon';
  coordinates: [number, number][][];
}

export interface HealthResponse {
  status: string;
  application: string;
  planning_tool_disclaimer: string;
  dataset_status: {
    osm_cache_present: boolean;
    osm_cache_file: string;
    osm_attribution: string;
  };
  database_counts: {
    corridors: number;
    sections: number;
    simulated_trips: number;
    alert_zones: number;
  };
  config_snapshot_hash: string;
}

export interface CorridorSummary {
  id: number;
  name: string;
  ref: string;
  length_m: number;
  length_km: number;
  utm_epsg: number;
  source_osm_ids: number[];
  dual_carriageway_note: string;
  sections_count: number;
  simulated_trips_count: number;
  alert_zones_count: number;
  centreline_geojson: GeoJsonLineString;
  osm_attribution: string;
  created_at: string;
}

export interface CorridorsListResponse {
  corridors: CorridorSummary[];
  count: number;
}

export interface BuildCorridorResponse {
  corridor: {
    id: number;
    name: string;
    ref: string;
    length_m: number;
    utm_epsg: number;
    source_osm_ids: number[];
    dual_carriageway_note: string;
    osm_attribution: string;
  };
  sections_count: number;
  data_source_flag: string;
}

export interface RoadSection {
  id: number;
  section_code: string;
  name: string;
  start_m: number;
  end_m: number;
  length_m: number;
  class: 'pedestrian-exposed' | 'junction-only' | string;
  exposure_score: number;
  features: {
    buildings?: number;
    bus_stops?: number;
    schools?: number;
    markets_shops?: number;
    crossings?: number;
    junctions?: number;
    service_roads?: number;
    [key: string]: number | undefined;
  };
  reference_speed: number;
  reference_speed_note: string;
  geometry: GeoJsonLineString;
  priority_score: number;
  priority_rank: number;
  priority_breakdown: Record<string, unknown>;
  data_quality_flags: string[];
}

export interface CorridorSectionsResponse {
  corridor_id: number;
  corridor_name: string;
  data_source_indicator: string;
  osm_attribution: string;
  sections: RoadSection[];
  count: number;
}

export interface AlertZone {
  id: number;
  section_id: string;
  section_name: string;
  direction: 'forward' | 'reverse' | string;
  lead_in_distance_m: number;
  lead_in_start_m: number;
  lead_in_location: GeoJsonPoint;
  geofence_polygon: GeoJsonPolygon;
  active_hours: string;
  message_en: string;
  message_hi: string;
  reference_speed_kmh: number;
  priority_score: number;
  priority_rank: number;
  repeat_alert_suppression_minutes: number;
  evidence_fields: {
    section_code?: string;
    start_m?: number;
    end_m?: number;
    length_m?: number;
    section_class?: string;
    exposure_score?: number;
    features?: Record<string, number>;
    priority_breakdown?: Record<string, unknown>;
    [key: string]: unknown;
  };
  data_quality_flags: string[];
  generated_at: string;
  config_snapshot_hash: string;
}

export interface ZonesListResponse {
  corridor_id: number;
  schema: string;
  schema_note: string;
  data_source_indicator: string;
  osm_attribution: string;
  zones: AlertZone[];
  count: number;
}

export interface SimulateTripsResponse {
  corridor_id: number;
  source: string;
  data_source_label: string;
  seed: number;
  count: number;
  trip_ids: number[];
  trips: {
    id: number;
    seed: number;
    direction: string;
    source: string;
    points_count: number;
  }[];
}

export interface SectionAggregateSpeed {
  n_passes?: number;
  n_observations?: number;
  mean_speed_kmh?: number | null;
  median_speed_kmh?: number | null;
  p85_speed_kmh?: number | null;
  p85_status?: string;
  source?: string;
  [key: string]: unknown;
}

export interface TripPassStat {
  section_id: string;
  section_name: string;
  direction: string;
  entry_speed_kmh: number;
  mean_speed_kmh: number;
  median_speed_kmh: number;
  min_speed_kmh: number;
  max_speed_kmh: number;
  n_observations: number;
  n_passes: number;
  entry_timestamp: string;
  source: string;
  section_aggregate: SectionAggregateSpeed;
}

export interface TripPassesResponse {
  trip_id: number;
  corridor_id: number;
  direction: string;
  source: string;
  data_source_label: string;
  passes: TripPassStat[];
  count: number;
}

export interface ReplayEvent {
  zone_id: number;
  section_id: string;
  section_name: string;
  direction: string;
  first_lead_in_entry: {
    chainage_m: number;
    timestamp: string;
    speed_kmh: number;
    source: string;
  };
  active_window: string;
  active_window_met: boolean;
  suppressed: boolean;
  alert_event: {
    fired: boolean;
    reason: string;
    timestamp: string | null;
    reference_speed_kmh: number;
    message_en: string | null;
    message_hi: string | null;
  };
  speed_at_alert_kmh: number | null;
  speed_at_section_entry_kmh: number | null;
  min_speed_inside_section_kmh: number | null;
  data_source: string;
  time_shift_flag?: string;
}

export interface TripReplayResponse {
  trip_id: number;
  corridor_id: number;
  direction: string;
  seed: number;
  source: string;
  data_source_label: string;
  time_shifted: boolean;
  requested_time_shift: string | null;
  events_count: number;
  alerts_fired_count: number;
  demo_notice?: string;
  events: ReplayEvent[];
}

export interface QualityReportResponse {
  corridor_id: number;
  corridor_name: string;
  corridor_ref: string;
  corridor_length_m: number;
  corridor_length_km: number;
  utm_epsg: number;
  number_of_sections: number;
  building_count_per_section: {
    section_id: string;
    name: string;
    start_m: number;
    end_m: number;
    building_count: number;
  }[];
  sections_with_missing_mapped_features: {
    section_id: string;
    name: string;
    missing_mapped_features: string[];
    note: string;
  }[];
  zero_mapped_building_stretches_exceeding_1km: {
    start_m: number;
    end_m: number;
    length_m: number;
  }[];
  number_of_simulated_trips: number;
  number_of_simulated_trace_points: number;
  source_labels: {
    map_data: string;
    trip_data: string;
    real_gpx_trips_present: boolean;
  };
  dual_carriageway_note: string;
  limitations: string[];
}
