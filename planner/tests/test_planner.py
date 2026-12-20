"""Focused unit and integration tests for Alert-Zone Planner."""
import json
import pytest
from django.test import Client
from shapely.geometry import LineString, Point

from config.planning_config import load_planning_config
from planner.models import Corridor, RoadSection, SimulatedTrip
from planner.services.corridor import compute_chainage_for_point_utm, utm_epsg_for_lon_lat
from planner.services.exposure import compute_bins, merge_habitation_bins, classify_section
from planner.services.priority import compute_priority_for_section
from planner.services.replay import replay_trip
from planner.services.trips import aggregate_section_speed_stats, generate_simulated_trips
from planner.services.zones import generate_alert_zones_for_corridor, zones_to_geojson


def test_chainage_on_synthetic_road():
    """Chainage along a synthetic 1000m UTM LineString matches exact distance along line."""
    line = LineString([(0.0, 0.0), (500.0, 0.0), (1000.0, 0.0)])
    assert compute_chainage_for_point_utm(line, Point(0.0, 0.0)) == pytest.approx(0.0)
    assert compute_chainage_for_point_utm(line, Point(250.0, 10.0)) == pytest.approx(250.0)
    assert compute_chainage_for_point_utm(line, Point(875.0, -5.0)) == pytest.approx(875.0)
    # UTM zone helper for northern India (~77.05E, 29.07N -> EPSG:32643)
    assert utm_epsg_for_lon_lat(77.05, 29.07) == 32643


def test_binning_and_section_merging():
    """50m bins, habitation threshold, 100m gap merge, and 150m min length work as configured."""
    cfg = load_planning_config()
    line = LineString([(0.0, 0.0), (600.0, 0.0)])
    # Place buildings (40m prox) + crossings (50m prox) to create two clusters separated by a 100m gap:
    # Cluster 1: features at 25m, 75m -> bins 0..150m; Cluster 2: features at 325m, 375m -> bins 300..450m
    # Wait: distance from 150..200m to 75m is 75m > 50m, distance from 200..250m to 325m is 75m > 50m.
    # Gap is 150..250m = 100m (bins 3 and 4), which is <= 100m gap_merge_tolerance_m!
    features = {
        "buildings": [
            {"osm_id": 1, "geom": Point(25.0, 10.0), "tags": {"building": "yes"}},
            {"osm_id": 2, "geom": Point(75.0, 10.0), "tags": {"building": "yes"}},
            {"osm_id": 3, "geom": Point(325.0, 10.0), "tags": {"building": "yes"}},
            {"osm_id": 4, "geom": Point(375.0, 10.0), "tags": {"building": "yes"}},
        ],
        "bus_stops": [],
        "schools": [],
        "markets_shops": [],
        "crossings": [
            {"osm_id": 10, "geom": Point(25.0, 5.0), "tags": {"highway": "crossing"}},
            {"osm_id": 11, "geom": Point(75.0, 5.0), "tags": {"highway": "crossing"}},
            {"osm_id": 12, "geom": Point(325.0, 5.0), "tags": {"highway": "crossing"}},
            {"osm_id": 13, "geom": Point(375.0, 5.0), "tags": {"highway": "crossing"}},
        ],
        "junctions": [],
        "service_roads": [],
    }
    bins = compute_bins(line, features, cfg)
    assert len(bins) == 12
    assert bins[0].is_habitation is True   # 0-50m
    assert bins[1].is_habitation is True   # 50-100m
    assert bins[2].is_habitation is True   # 100-150m (within 50m of 75m)
    assert bins[3].is_habitation is False  # 150-200m
    assert bins[4].is_habitation is False  # 200-250m
    assert bins[5].is_habitation is True   # 250-300m (within 50m of 325m)

    groups = merge_habitation_bins(bins, gap_tolerance_m=100.0, min_length_m=150.0)
    assert len(groups) == 1
    assert groups[0][0].start_m == pytest.approx(0.0)
    assert groups[0][-1].end_m == pytest.approx(450.0)

    # Classification check
    assert classify_section({"buildings": 2, "bus_stops": 1, "schools": 0, "markets_shops": 0, "crossings": 0, "junctions": 0}) == "pedestrian-exposed"
    assert classify_section({"buildings": 0, "bus_stops": 0, "schools": 0, "markets_shops": 0, "crossings": 0, "junctions": 2}) == "junction-only"
    assert classify_section({"buildings": 3, "bus_stops": 0, "schools": 0, "markets_shops": 0, "crossings": 0, "junctions": 0}) is None


def test_p85_sample_size_gate():
    """P85 is ONLY reported when n_passes >= 15; smaller samples get 'insufficient sample - indicative only'."""
    small_passes = [
        {
            "n_passes": 1,
            "n_observations": 20,
            "mean_speed_kmh": 50.0 + i,
            "min_speed_kmh": 45.0,
            "max_speed_kmh": 60.0,
        }
        for i in range(14)
    ]
    res_14 = aggregate_section_speed_stats(small_passes, p85_min_sample=15)
    assert res_14["n_passes"] == 14
    assert res_14["p85_kmh"] is None
    assert res_14["flag"] == "insufficient sample - indicative only"
    assert res_14["mean_kmh"] is not None
    assert res_14["data_source"] == "SIMULATED"

    passes_15 = small_passes + [
        {
            "n_passes": 1,
            "n_observations": 20,
            "mean_speed_kmh": 64.0,
            "min_speed_kmh": 45.0,
            "max_speed_kmh": 65.0,
        }
    ]
    res_15 = aggregate_section_speed_stats(passes_15, p85_min_sample=15)
    assert res_15["n_passes"] == 15
    assert res_15["p85_kmh"] is not None
    assert res_15["flag"] == "SIMULATED_DATA_P85_AVAILABLE"


def test_priority_formula():
    """Verify transparent priority_score = exposure_component * speed_gap_factor * time_window_weight."""
    cfg = load_planning_config()

    # No speed data case
    no_speed = compute_priority_for_section(
        exposure_score=10.0,
        reference_speed_kmh=30,
        pass_stats=[],
        config=cfg,
    )
    assert no_speed["data_source_flag"] == "no speed data"
    assert no_speed["final_score"] == pytest.approx(10.0)

    # Simulated speed data inside active window (19:00), mean 60 km/h vs ref 30 km/h -> gap 30 -> factor 2.0 -> tw 1.25 -> 10 * 2.0 * 1.25 = 25.0
    sim_pass = [
        {
            "n_passes": 1,
            "n_observations": 10,
            "mean_speed_kmh": 60.0,
            "min_speed_kmh": 55.0,
            "max_speed_kmh": 65.0,
            "entry_timestamp": "2026-01-15T19:00:00+05:30",
        }
    ]
    with_speed = compute_priority_for_section(
        exposure_score=10.0,
        reference_speed_kmh=30,
        pass_stats=sim_pass,
        config=cfg,
    )
    assert with_speed["data_source_flag"] == "SIMULATED"
    assert with_speed["speed_gap_kmh"] == pytest.approx(30.0)
    assert with_speed["speed_gap_factor"] == pytest.approx(2.0)
    assert with_speed["time_window_weight"] == pytest.approx(1.25)
    assert with_speed["final_score"] == pytest.approx(25.0)


@pytest.mark.django_db
def test_deterministic_simulation_and_geojson_and_replay():
    """Verify deterministic simulation, valid GeoJSON export, and replay active-window + suppression logic."""
    cfg = load_planning_config()
    corridor = Corridor.objects.create(
        name="Synthetic Test Corridor",
        ref="NH-TEST",
        source_osm_ids=[1],
        utm_epsg=32643,
        length_m=3000.0,
        centreline_geojson={"type": "LineString", "coordinates": [[77.0, 29.0], [77.03, 29.0]]},
        centreline_utm_coords=[[700000.0, 3210000.0], [703000.0, 3210000.0]],
        osm_cache_file="",
    )
    sec = RoadSection.objects.create(
        corridor=corridor,
        section_code="SEC-001",
        name="Test Village",
        start_m=1500.0,
        end_m=1800.0,
        length_m=300.0,
        section_class="pedestrian-exposed",
        exposure_score=12.0,
        features={"buildings": 5, "bus_stops": 1},
        reference_speed_kmh=30,
        geometry_geojson={"type": "LineString", "coordinates": [[77.015, 29.0], [77.018, 29.0]]},
        priority_score=20.0,
        priority_rank=1,
        priority_breakdown={"final_score": 20.0},
        data_quality_flags=[],
    )

    trips_a = generate_simulated_trips(corridor, [sec], cfg, seed=42, count=2)
    trips_b = generate_simulated_trips(corridor, [sec], cfg, seed=42, count=2)
    assert trips_a[0].source == "simulated"
    assert trips_a[0].points == trips_b[0].points

    zones = generate_alert_zones_for_corridor(corridor, [sec], cfg)
    assert len(zones) == 2  # forward + reverse

    fc = zones_to_geojson(corridor, zones)
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 2
    assert fc["metadata"]["osm_attribution"] == "(c) OpenStreetMap contributors, ODbL"
    for feat in fc["features"]:
        assert feat["type"] == "Feature"
        assert feat["geometry"]["type"] == "Polygon"
        assert len(feat["geometry"]["coordinates"][0]) >= 4

    # Replay inside active window (19:00) -> fires
    rep_active = replay_trip(trips_a[0], zones, cfg, time_shift="19:00")
    assert rep_active["source"] == "simulated"
    assert rep_active["demo_notice"] == "TIME-SHIFTED FOR DEMO"
    assert rep_active["alerts_fired_count"] == 1
    assert rep_active["events"][0]["active_window_met"] is True
    assert rep_active["events"][0]["alert_event"]["fired"] is True

    # Replay outside active window (14:00) -> does NOT fire
    rep_outside = replay_trip(trips_a[0], zones, cfg, time_shift="14:00")
    assert rep_outside["demo_notice"] == "TIME-SHIFTED FOR DEMO"
    assert rep_outside["alerts_fired_count"] == 0
    assert rep_outside["events"][0]["active_window_met"] is False
    assert rep_outside["events"][0]["alert_event"]["fired"] is False


@pytest.mark.django_db
def test_api_end_to_end():
    """Smoke test all required API endpoints against cached OSM data."""
    client = Client()

    r_health = client.get("/api/health/")
    assert r_health.status_code == 200
    assert r_health.json()["dataset_status"]["osm_cache_present"] is True

    r_build = client.post(
        "/api/corridors/build/",
        data=json.dumps({"name": "NH-44 Murthal-Ganaur", "ref": "NH44"}),
        content_type="application/json",
    )
    assert r_build.status_code == 201
    cid = r_build.json()["corridor"]["id"]

    r_list = client.get("/api/corridors/")
    assert r_list.status_code == 200
    assert r_list.json()["count"] >= 1

    r_sec = client.get(f"/api/corridors/{cid}/sections/")
    assert r_sec.status_code == 200
    assert r_sec.json()["count"] >= 1

    r_sim = client.post(
        "/api/trips/simulate/",
        data=json.dumps({"seed": 42, "count": 3, "corridor_id": cid}),
        content_type="application/json",
    )
    assert r_sim.status_code == 201
    assert r_sim.json()["source"] == "simulated"
    tid = r_sim.json()["trip_ids"][0]

    r_passes = client.get(f"/api/trips/{tid}/passes/")
    assert r_passes.status_code == 200
    assert r_passes.json()["source"] == "simulated"

    r_replay = client.get(f"/api/trips/{tid}/replay/?time_shift=19:00")
    assert r_replay.status_code == 200
    assert r_replay.json()["demo_notice"] == "TIME-SHIFTED FOR DEMO"

    r_zones = client.get(f"/api/zones/?corridor={cid}")
    assert r_zones.status_code == 200
    assert r_zones.json()["count"] >= 2

    r_geo = client.get(f"/api/export/zones.geojson?corridor={cid}")
    assert r_geo.status_code == 200
    assert r_geo.json()["type"] == "FeatureCollection"

    r_csv = client.get(f"/api/export/zones.csv?corridor={cid}")
    assert r_csv.status_code == 200
    assert "section_id" in r_csv.content.decode("utf-8")

    r_qual = client.get(f"/api/quality/{cid}/")
    assert r_qual.status_code == 200
    assert r_qual.json()["number_of_simulated_trips"] == 3
