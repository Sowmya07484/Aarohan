"""Direction-specific alert-zone generation and GeoJSON/CSV export."""
import csv
import io
import json
from typing import Any

import pyproj
from django.utils import timezone
from shapely.geometry import LineString, Point, Polygon, mapping
from shapely.ops import substring, transform

from config.planning_config import get_config_hash
from planner.models import AlertZone, Corridor, RoadSection


def _build_zone_geometries(
    centreline_utm: LineString,
    to_wgs84: pyproj.Transformer,
    span_start_m: float,
    span_end_m: float,
    lead_in_pt_m: float,
    half_width_m: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build lead-in Point GeoJSON and buffered geofence Polygon GeoJSON in WGS84."""
    pt_utm = centreline_utm.interpolate(lead_in_pt_m)
    lon, lat = to_wgs84.transform(pt_utm.x, pt_utm.y)
    lead_in_geojson = mapping(Point(round(lon, 6), round(lat, 6)))

    s_lo = max(0.0, min(span_start_m, span_end_m))
    s_hi = min(float(centreline_utm.length), max(span_start_m, span_end_m))
    if s_hi - s_lo < 1.0:
        poly_utm = pt_utm.buffer(half_width_m)
    else:
        sub = substring(centreline_utm, s_lo, s_hi)
        poly_utm = sub.buffer(half_width_m, cap_style="flat")

    poly_wgs84 = transform(to_wgs84.transform, poly_utm)
    if not isinstance(poly_wgs84, Polygon):
        poly_wgs84 = poly_wgs84.convex_hull
    return lead_in_geojson, mapping(poly_wgs84)


def generate_alert_zones_for_corridor(
    corridor: Corridor,
    sections: list[RoadSection],
    config: dict[str, Any],
) -> list[AlertZone]:
    """Generate forward and reverse alert zones for every ranked section."""
    AlertZone.objects.filter(corridor=corridor).delete()

    centreline_utm = LineString(corridor.centreline_utm_coords)
    total_len = float(centreline_utm.length)
    to_wgs84 = pyproj.Transformer.from_crs(
        f"EPSG:{corridor.utm_epsg}", "EPSG:4326", always_xy=True
    )

    lead_in_m = float(config.get("lead_in_distance_m", 1000.0))
    half_width_m = float(config.get("geofence_half_width_m", 60.0))
    suppression_min = int(config.get("repeat_alert_suppression_minutes", 30))
    active_win = config.get("active_window", {"start": "18:00", "end": "22:00"})
    active_hours = f"{active_win['start']}-{active_win['end']}"
    cfg_hash = get_config_hash(config)
    now_ts = timezone.now()

    created: list[AlertZone] = []

    for sec in sections:
        for direction in ("forward", "reverse"):
            if direction == "forward":
                lead_in_start_m = round(max(0.0, sec.start_m - lead_in_m), 2)
                actual_lead_in = round(sec.start_m - lead_in_start_m, 2)
                span_a, span_b = lead_in_start_m, sec.end_m
            else:
                lead_in_start_m = round(min(total_len, sec.end_m + lead_in_m), 2)
                actual_lead_in = round(lead_in_start_m - sec.end_m, 2)
                span_a, span_b = sec.start_m, lead_in_start_m

            lead_in_geojson, poly_geojson = _build_zone_geometries(
                centreline_utm=centreline_utm,
                to_wgs84=to_wgs84,
                span_start_m=span_a,
                span_end_m=span_b,
                lead_in_pt_m=lead_in_start_m,
                half_width_m=half_width_m,
            )

            msg_en = (
                f"Caution: Approaching {sec.name} ({sec.section_class}, {direction}bound). "
                f"Planning reference speed: {sec.reference_speed_kmh} km/h "
                f"(planning reference only, not a legal speed limit)."
            )
            msg_hi = (
                f"सावधान: आगे {sec.name} ({sec.section_class}) क्षेत्र है। "
                f"अनुशंसित योजना गति: {sec.reference_speed_kmh} किमी/घंटा "
                f"(केवल योजना संदर्भ, वैधानिक गति सीमा नहीं)।"
            )

            evidence = {
                "section_code": sec.section_code,
                "start_m": sec.start_m,
                "end_m": sec.end_m,
                "length_m": sec.length_m,
                "section_class": sec.section_class,
                "exposure_score": sec.exposure_score,
                "features": sec.features,
                "priority_breakdown": sec.priority_breakdown,
            }

            zone = AlertZone.objects.create(
                corridor=corridor,
                section=sec,
                direction=direction,
                lead_in_distance_m=actual_lead_in,
                lead_in_start_m=lead_in_start_m,
                lead_in_location_geojson=lead_in_geojson,
                geofence_polygon_geojson=poly_geojson,
                active_hours=active_hours,
                message_en=msg_en,
                message_hi=msg_hi,
                reference_speed_kmh=sec.reference_speed_kmh,
                priority_score=sec.priority_score,
                priority_rank=sec.priority_rank,
                repeat_alert_suppression_minutes=suppression_min,
                evidence_fields=evidence,
                data_quality_flags=sec.data_quality_flags,
                generated_at=now_ts,
                config_snapshot_hash=cfg_hash,
            )
            created.append(zone)

    return created


def zones_to_geojson(corridor: Corridor, zones: list[AlertZone]) -> dict[str, Any]:
    """Serialize alert zones into a valid GeoJSON FeatureCollection with proposed schema metadata."""
    features: list[dict[str, Any]] = []
    for z in zones:
        features.append(
            {
                "type": "Feature",
                "id": f"{z.section.section_code}-{z.direction}",
                "geometry": z.geofence_polygon_geojson,
                "properties": {
                    "zone_id": z.id,
                    "section_id": z.section.section_code,
                    "section_name": z.section.name,
                    "direction": z.direction,
                    "lead_in_distance_m": z.lead_in_distance_m,
                    "lead_in_start_m": z.lead_in_start_m,
                    "lead_in_location": z.lead_in_location_geojson,
                    "active_hours": z.active_hours,
                    "message_en": z.message_en,
                    "message_hi": z.message_hi,
                    "reference_speed_kmh": z.reference_speed_kmh,
                    "reference_speed_note": "Planning reference speed only; authorities determine enforceable limits under MV Act Sec 112.",
                    "priority_score": z.priority_score,
                    "priority_rank": z.priority_rank,
                    "repeat_alert_suppression_minutes": z.repeat_alert_suppression_minutes,
                    "evidence": z.evidence_fields,
                    "data_quality_flags": z.data_quality_flags,
                    "generated_at": z.generated_at.isoformat(),
                    "config_snapshot_hash": z.config_snapshot_hash,
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "metadata": {
            "schema": "alert-zone-planner-proposed-v1",
            "schema_note": "Proposed research/planning export schema. Not claimed to be compatible with NHAI or telecom systems.",
            "corridor_id": corridor.id,
            "corridor_name": corridor.name,
            "corridor_ref": corridor.ref,
            "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            "zone_count": len(features),
        },
        "features": features,
    }


def zones_to_csv(zones: list[AlertZone]) -> str:
    """Serialize alert zones to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "zone_id",
            "section_id",
            "section_name",
            "direction",
            "priority_rank",
            "priority_score",
            "reference_speed_kmh",
            "lead_in_distance_m",
            "lead_in_start_m",
            "active_hours",
            "repeat_alert_suppression_minutes",
            "data_quality_flags",
            "config_snapshot_hash",
            "message_en",
        ]
    )
    for z in zones:
        writer.writerow(
            [
                z.id,
                z.section.section_code,
                z.section.name,
                z.direction,
                z.priority_rank,
                z.priority_score,
                z.reference_speed_kmh,
                z.lead_in_distance_m,
                z.lead_in_start_m,
                z.active_hours,
                z.repeat_alert_suppression_minutes,
                ";".join(z.data_quality_flags),
                z.config_snapshot_hash,
                z.message_en,
            ]
        )
    return output.getvalue()
