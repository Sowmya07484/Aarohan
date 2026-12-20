"""JSON API views for Alert-Zone Planner for Village Stretches."""
import json
from pathlib import Path
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from config.planning_config import get_config_hash, load_planning_config
from planner.models import AlertZone, Corridor, RoadSection, SimulatedTrip
from planner.services.corridor import extract_corridor_from_osm, load_osm_cache
from planner.services.exposure import identify_sections
from planner.services.priority import rank_corridor_sections
from planner.services.quality import build_quality_report
from planner.services.replay import replay_trip
from planner.services.trips import aggregate_section_speed_stats, generate_simulated_trips
from planner.services.zones import (
    generate_alert_zones_for_corridor,
    zones_to_csv,
    zones_to_geojson,
)


def _parse_json_body(request: HttpRequest) -> dict[str, Any]:
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid JSON payload: {exc}") from exc


def build_corridor_pipeline(
    name: str | None = None,
    ref: str | None = None,
    cache_path: Path | None = None,
) -> tuple[Corridor, list[RoadSection]]:
    """Load cached OSM corridor, extract sections, and rank by exposure."""
    cfg = load_planning_config()
    resolved_cache = cache_path or (settings.CACHE_DIR / "corridor_osm.json")
    osm_data = load_osm_cache(resolved_cache)
    extracted = extract_corridor_from_osm(osm_data, name=name, ref=ref)

    corridor = Corridor.objects.create(
        name=extracted.corridor_name,
        ref=extracted.corridor_ref,
        source_osm_ids=extracted.source_osm_ids,
        utm_epsg=extracted.utm_epsg,
        length_m=round(extracted.length_m, 2),
        centreline_geojson={
            "type": "LineString",
            "coordinates": [list(c) for c in extracted.centreline_wgs84.coords],
        },
        centreline_utm_coords=[list(c) for c in extracted.centreline_utm.coords],
        osm_cache_file=str(resolved_cache),
        dual_carriageway_note=extracted.dual_carriageway_note,
    )

    _, merged_sections = identify_sections(extracted, cfg)
    db_sections: list[RoadSection] = []
    for sec in merged_sections:
        db_sections.append(
            RoadSection.objects.create(
                corridor=corridor,
                section_code=sec.section_code,
                name=sec.name,
                start_m=sec.start_m,
                end_m=sec.end_m,
                length_m=sec.length_m,
                section_class=sec.section_class,
                exposure_score=sec.exposure_score,
                features=sec.features,
                reference_speed_kmh=sec.reference_speed_kmh,
                geometry_geojson=sec.geometry_geojson,
                data_quality_flags=sec.data_quality_flags,
            )
        )

    ranked = rank_corridor_sections(db_sections, cfg)
    return corridor, ranked


@require_GET
def health_view(request: HttpRequest) -> JsonResponse:
    cache_path = settings.CACHE_DIR / "corridor_osm.json"
    cfg = load_planning_config()
    return JsonResponse(
        {
            "status": "ok",
            "application": "Alert-Zone Planner for Village Stretches",
            "planning_tool_disclaimer": "Planning and research prototype only; not a consumer app or live enforcement system.",
            "dataset_status": {
                "osm_cache_present": cache_path.exists(),
                "osm_cache_file": str(cache_path),
                "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            },
            "database_counts": {
                "corridors": Corridor.objects.count(),
                "sections": RoadSection.objects.count(),
                "simulated_trips": SimulatedTrip.objects.count(),
                "alert_zones": AlertZone.objects.count(),
            },
            "config_snapshot_hash": get_config_hash(cfg),
        }
    )


@csrf_exempt
@require_POST
def corridors_build_view(request: HttpRequest) -> JsonResponse:
    try:
        body = _parse_json_body(request)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    name = body.get("name")
    ref = body.get("ref")

    try:
        corridor, ranked = build_corridor_pipeline(name=name, ref=ref)
    except FileNotFoundError as exc:
        return JsonResponse({"error": str(exc)}, status=404)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse(
        {
            "corridor": {
                "id": corridor.id,
                "name": corridor.name,
                "ref": corridor.ref,
                "length_m": corridor.length_m,
                "utm_epsg": corridor.utm_epsg,
                "source_osm_ids": corridor.source_osm_ids,
                "dual_carriageway_note": corridor.dual_carriageway_note,
                "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            },
            "sections_count": len(ranked),
            "data_source_flag": "no speed data",
        },
        status=201,
    )


@require_GET
def corridors_list_view(request: HttpRequest) -> JsonResponse:
    corridors = Corridor.objects.order_by("-created_at", "-id")
    items = [
        {
            "id": c.id,
            "name": c.name,
            "ref": c.ref,
            "length_m": c.length_m,
            "length_km": round(c.length_m / 1000.0, 3),
            "utm_epsg": c.utm_epsg,
            "source_osm_ids": c.source_osm_ids,
            "dual_carriageway_note": c.dual_carriageway_note,
            "sections_count": c.sections.count(),
            "simulated_trips_count": c.trips.count(),
            "alert_zones_count": c.alert_zones.count(),
            "centreline_geojson": c.centreline_geojson,
            "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            "created_at": c.created_at.isoformat(),
        }
        for c in corridors
    ]
    return JsonResponse({"corridors": items, "count": len(items)})


@require_GET
def corridor_sections_view(request: HttpRequest, corridor_id: int) -> JsonResponse:
    try:
        corridor = Corridor.objects.get(id=corridor_id)
    except Corridor.DoesNotExist:
        return JsonResponse({"error": f"Corridor {corridor_id} not found."}, status=404)

    sections = corridor.sections.order_by("priority_rank", "start_m")
    payload = [
        {
            "id": s.id,
            "section_code": s.section_code,
            "name": s.name,
            "start_m": s.start_m,
            "end_m": s.end_m,
            "length_m": s.length_m,
            "class": s.section_class,
            "exposure_score": s.exposure_score,
            "features": s.features,
            "reference_speed": s.reference_speed_kmh,
            "reference_speed_note": "Planning reference speed only; not a legal speed limit (MV Act Sec 112).",
            "geometry": s.geometry_geojson,
            "priority_score": s.priority_score,
            "priority_rank": s.priority_rank,
            "priority_breakdown": s.priority_breakdown,
            "data_quality_flags": s.data_quality_flags,
        }
        for s in sections
    ]
    has_sim = corridor.trips.exists()
    return JsonResponse(
        {
            "corridor_id": corridor.id,
            "corridor_name": corridor.name,
            "data_source_indicator": "SIMULATED trips included" if has_sim else "OSM exposure only (no speed data)",
            "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            "sections": payload,
            "count": len(payload),
        }
    )


@csrf_exempt
@require_POST
def trips_simulate_view(request: HttpRequest) -> JsonResponse:
    try:
        body = _parse_json_body(request)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    cfg = load_planning_config()
    seed = int(body.get("seed", cfg["simulation"]["default_seed"]))
    count = int(body.get("count", 3))
    if count < 1 or count > 50:
        return JsonResponse({"error": "count must be between 1 and 50."}, status=400)

    corridor_id = body.get("corridor_id")
    if corridor_id is not None:
        try:
            corridor = Corridor.objects.get(id=int(corridor_id))
        except (Corridor.DoesNotExist, ValueError):
            return JsonResponse({"error": f"Corridor {corridor_id} not found."}, status=404)
    else:
        corridor = Corridor.objects.order_by("-id").first()
        if corridor is None:
            return JsonResponse({"error": "No corridor built yet. Call POST /api/corridors/build/ first."}, status=404)

    sections = list(corridor.sections.all())
    speed_override = body.get("speed_profile") if isinstance(body.get("speed_profile"), dict) else None
    trips = generate_simulated_trips(
        corridor=corridor,
        sections=sections,
        config=cfg,
        seed=seed,
        count=count,
        speed_profile_override=speed_override,
    )
    rank_corridor_sections(sections, cfg)

    return JsonResponse(
        {
            "corridor_id": corridor.id,
            "source": "simulated",
            "data_source_label": "SIMULATED - Synthetic vehicle trips generated for planning demonstration only",
            "seed": seed,
            "count": len(trips),
            "trip_ids": [t.id for t in trips],
            "trips": [
                {
                    "id": t.id,
                    "seed": t.seed,
                    "direction": t.direction,
                    "source": t.source,
                    "points_count": len(t.points),
                }
                for t in trips
            ],
        },
        status=201,
    )


@require_GET
def trip_passes_view(request: HttpRequest, trip_id: int) -> JsonResponse:
    try:
        trip = SimulatedTrip.objects.get(id=trip_id)
    except SimulatedTrip.DoesNotExist:
        return JsonResponse({"error": f"Trip {trip_id} not found."}, status=404)

    cfg = load_planning_config()
    p85_min = int(cfg.get("p85_min_sample", 15))
    passes = trip.pass_stats.select_related("section").order_by("section__start_m")

    pass_list = []
    for p in passes:
        # Also show aggregate status across all simulated passes for that section
        all_sec_passes = list(p.section.pass_stats.all())
        agg = aggregate_section_speed_stats(all_sec_passes, p85_min_sample=p85_min)
        pass_list.append(
            {
                "section_id": p.section.section_code,
                "section_name": p.section.name,
                "direction": p.direction,
                "entry_speed_kmh": p.entry_speed_kmh,
                "mean_speed_kmh": p.mean_speed_kmh,
                "median_speed_kmh": p.median_speed_kmh,
                "min_speed_kmh": p.min_speed_kmh,
                "max_speed_kmh": p.max_speed_kmh,
                "n_observations": p.n_observations,
                "n_passes": p.n_passes,
                "entry_timestamp": p.entry_timestamp,
                "source": "simulated",
                "section_aggregate": agg,
            }
        )

    return JsonResponse(
        {
            "trip_id": trip.id,
            "corridor_id": trip.corridor_id,
            "direction": trip.direction,
            "source": "simulated",
            "data_source_label": "SIMULATED - Speed statistics derived from synthetic trip only",
            "passes": pass_list,
            "count": len(pass_list),
        }
    )


@require_GET
def trip_replay_view(request: HttpRequest, trip_id: int) -> JsonResponse:
    try:
        trip = SimulatedTrip.objects.get(id=trip_id)
    except SimulatedTrip.DoesNotExist:
        return JsonResponse({"error": f"Trip {trip_id} not found."}, status=404)

    cfg = load_planning_config()
    zones = list(AlertZone.objects.filter(corridor=trip.corridor).select_related("section"))
    if not zones:
        sections = list(trip.corridor.sections.order_by("priority_rank", "start_m"))
        zones = generate_alert_zones_for_corridor(trip.corridor, sections, cfg)

    time_shift = request.GET.get("time_shift")
    try:
        result = replay_trip(trip, zones, cfg, time_shift=time_shift)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    return JsonResponse(result)


def _resolve_corridor(request: HttpRequest) -> Corridor | None:
    cid = request.GET.get("corridor")
    if cid:
        try:
            return Corridor.objects.get(id=int(cid))
        except (Corridor.DoesNotExist, ValueError):
            return None
    return Corridor.objects.order_by("-id").first()


@require_GET
def zones_list_view(request: HttpRequest) -> JsonResponse:
    corridor = _resolve_corridor(request)
    if corridor is None:
        return JsonResponse({"error": "Corridor not found."}, status=404)

    cfg = load_planning_config()
    zones = list(AlertZone.objects.filter(corridor=corridor).select_related("section"))
    if not zones:
        sections = list(corridor.sections.order_by("priority_rank", "start_m"))
        zones = generate_alert_zones_for_corridor(corridor, sections, cfg)

    has_sim = corridor.trips.exists()
    items = [
        {
            "id": z.id,
            "section_id": z.section.section_code,
            "section_name": z.section.name,
            "direction": z.direction,
            "lead_in_distance_m": z.lead_in_distance_m,
            "lead_in_start_m": z.lead_in_start_m,
            "lead_in_location": z.lead_in_location_geojson,
            "geofence_polygon": z.geofence_polygon_geojson,
            "active_hours": z.active_hours,
            "message_en": z.message_en,
            "message_hi": z.message_hi,
            "reference_speed_kmh": z.reference_speed_kmh,
            "priority_score": z.priority_score,
            "priority_rank": z.priority_rank,
            "repeat_alert_suppression_minutes": z.repeat_alert_suppression_minutes,
            "evidence_fields": z.evidence_fields,
            "data_quality_flags": z.data_quality_flags,
            "generated_at": z.generated_at.isoformat(),
            "config_snapshot_hash": z.config_snapshot_hash,
        }
        for z in zones
    ]
    return JsonResponse(
        {
            "corridor_id": corridor.id,
            "schema": "alert-zone-planner-proposed-v1",
            "schema_note": "Proposed planning schema; not claimed to be compatible with NHAI or telecom systems.",
            "data_source_indicator": "SIMULATED speed contribution included" if has_sim else "OSM exposure only (no speed data)",
            "osm_attribution": "(c) OpenStreetMap contributors, ODbL",
            "zones": items,
            "count": len(items),
        }
    )


@require_GET
def export_zones_geojson_view(request: HttpRequest) -> JsonResponse:
    corridor = _resolve_corridor(request)
    if corridor is None:
        return JsonResponse({"error": "Corridor not found."}, status=404)

    cfg = load_planning_config()
    zones = list(AlertZone.objects.filter(corridor=corridor).select_related("section"))
    if not zones:
        sections = list(corridor.sections.order_by("priority_rank", "start_m"))
        zones = generate_alert_zones_for_corridor(corridor, sections, cfg)

    fc = zones_to_geojson(corridor, zones)
    fc["metadata"]["data_source_indicator"] = (
        "SIMULATED speed contribution included" if corridor.trips.exists() else "OSM exposure only (no speed data)"
    )
    return JsonResponse(fc)


@require_GET
def export_zones_csv_view(request: HttpRequest) -> HttpResponse:
    corridor = _resolve_corridor(request)
    if corridor is None:
        return JsonResponse({"error": "Corridor not found."}, status=404)

    cfg = load_planning_config()
    zones = list(AlertZone.objects.filter(corridor=corridor).select_related("section"))
    if not zones:
        sections = list(corridor.sections.order_by("priority_rank", "start_m"))
        zones = generate_alert_zones_for_corridor(corridor, sections, cfg)

    csv_text = zones_to_csv(zones)
    resp = HttpResponse(csv_text, content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="corridor_{corridor.id}_zones.csv"'
    return resp


@require_GET
def quality_report_view(request: HttpRequest, corridor_id: int) -> JsonResponse:
    try:
        corridor = Corridor.objects.get(id=corridor_id)
    except Corridor.DoesNotExist:
        return JsonResponse({"error": f"Corridor {corridor_id} not found."}, status=404)

    cfg = load_planning_config()
    sections = list(corridor.sections.order_by("start_m"))
    trips = list(corridor.trips.all())
    report = build_quality_report(corridor, sections, trips, cfg)
    return JsonResponse(report)
