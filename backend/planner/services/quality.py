"""Corridor and data-quality reporting."""
from pathlib import Path
from typing import Any

from planner.models import Corridor, RoadSection, SimulatedTrip
from planner.services.corridor import extract_corridor_from_osm, load_osm_cache
from planner.services.exposure import compute_bins


def build_quality_report(
    corridor: Corridor,
    sections: list[RoadSection],
    trips: list[SimulatedTrip],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Build transparent data-quality and coverage report for a corridor."""
    building_counts_per_section = [
        {
            "section_id": s.section_code,
            "name": s.name,
            "start_m": s.start_m,
            "end_m": s.end_m,
            "building_count": s.features.get("buildings", 0),
        }
        for s in sections
    ]

    sections_missing_features = []
    for s in sections:
        missing = []
        for feat_key in ("buildings", "bus_stops", "schools", "markets_shops", "crossings"):
            if s.features.get(feat_key, 0) == 0:
                missing.append(feat_key)
        if missing:
            sections_missing_features.append(
                {
                    "section_id": s.section_code,
                    "name": s.name,
                    "missing_mapped_features": missing,
                    "note": "Absence in OpenStreetMap indicates unmapped or absent tags, not proof that features do not exist on the ground.",
                }
            )

    # Calculate stretches with zero mapped buildings exceeding 1 km from cached OSM
    zero_building_stretches: list[dict[str, Any]] = []
    threshold_m = float(config.get("quality", {}).get("zero_building_stretch_threshold_m", 1000.0))
    cache_path = Path(corridor.osm_cache_file) if corridor.osm_cache_file else None
    if cache_path and cache_path.exists():
        osm_data = load_osm_cache(cache_path)
        extracted = extract_corridor_from_osm(osm_data, name=corridor.name, ref=corridor.ref)
        bins = compute_bins(extracted.centreline_utm, extracted.features_utm, config)
        run_start: float | None = None
        run_end: float | None = None
        for b in bins:
            if b.counts.get("buildings", 0) == 0:
                if run_start is None:
                    run_start = b.start_m
                run_end = b.end_m
            else:
                if run_start is not None and run_end is not None:
                    if (run_end - run_start) > threshold_m:
                        zero_building_stretches.append(
                            {
                                "start_m": round(run_start, 2),
                                "end_m": round(run_end, 2),
                                "length_m": round(run_end - run_start, 2),
                            }
                        )
                run_start = None
                run_end = None
        if run_start is not None and run_end is not None and (run_end - run_start) > threshold_m:
            zero_building_stretches.append(
                {
                    "start_m": round(run_start, 2),
                    "end_m": round(run_end, 2),
                    "length_m": round(run_end - run_start, 2),
                }
            )

    total_trace_points = sum(len(t.points or []) for t in trips)

    return {
        "corridor_id": corridor.id,
        "corridor_name": corridor.name,
        "corridor_ref": corridor.ref,
        "corridor_length_m": round(corridor.length_m, 2),
        "corridor_length_km": round(corridor.length_m / 1000.0, 3),
        "utm_epsg": corridor.utm_epsg,
        "number_of_sections": len(sections),
        "building_count_per_section": building_counts_per_section,
        "sections_with_missing_mapped_features": sections_missing_features,
        "zero_mapped_building_stretches_exceeding_1km": zero_building_stretches,
        "number_of_simulated_trips": len(trips),
        "number_of_simulated_trace_points": total_trace_points,
        "source_labels": {
            "map_data": "(c) OpenStreetMap contributors, ODbL",
            "trip_data": "SIMULATED" if trips else "NONE",
            "real_gpx_trips_present": False,
        },
        "dual_carriageway_note": corridor.dual_carriageway_note or "Single carriageway or unified centreline.",
        "limitations": [
            "OpenStreetMap completeness varies; missing OSM features (such as zero mapped buildings or crossings) do NOT prove a location has no buildings or pedestrian crossings on the ground.",
            "All vehicle trips and speed statistics in this prototype are SIMULATED from a configurable synthetic profile and do NOT represent actual traffic behaviour or field measurements.",
            "P85 speed is only reported when n_passes >= 15; smaller samples are flagged 'insufficient sample - indicative only'.",
            "Reference speeds (30 km/h pedestrian-exposed, 50 km/h junction-only) are planning assumptions, NOT enforceable legal speed limits (Motor Vehicles Act, Section 112).",
            "Alert-zone GeoJSON/CSV exports use a proposed research schema and are not claimed to be compatible with NHAI or telecom systems.",
        ],
    }
