"""Deterministic seeded simulated trip generator and section pass statistics."""
import random
import statistics
from datetime import datetime, timedelta, timezone
from typing import Any

import pyproj
from shapely.geometry import LineString

from planner.models import Corridor, RoadSection, SectionPassStat, SimulatedTrip


IST = timezone(timedelta(hours=5, minutes=30))


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        raise ValueError("Empty values for percentile")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f])


def generate_simulated_trips(
    corridor: Corridor,
    sections: list[RoadSection],
    config: dict[str, Any],
    seed: int = 42,
    count: int = 3,
    speed_profile_override: dict[str, Any] | None = None,
) -> list[SimulatedTrip]:
    """
    Generate deterministic, seeded synthetic trips along the actual corridor geometry.
    Every trip is explicitly tagged source='simulated'.
    """
    sim_cfg = {**config.get("simulation", {}), **(speed_profile_override or {})}
    spacing_m = float(sim_cfg.get("point_spacing_m", 25.0))
    base_cruise = float(sim_cfg.get("base_cruise_kmh", 72.0))
    village_slowdown = float(sim_cfg.get("village_slowdown_kmh", 54.0))
    noise_kmh = float(sim_cfg.get("speed_noise_kmh", 4.0))

    centreline_utm = LineString(corridor.centreline_utm_coords)
    total_len = float(centreline_utm.length)
    to_wgs84 = pyproj.Transformer.from_crs(
        f"EPSG:{corridor.utm_epsg}", "EPSG:4326", always_xy=True
    )

    rng = random.Random(seed)
    base_time = datetime(2026, 1, 15, 18, 15, 0, tzinfo=IST)

    created_trips: list[SimulatedTrip] = []
    sec_ranges = [(s.start_m, s.end_m, s) for s in sections]

    for i in range(count):
        trip_seed = seed + i
        trip_rng = random.Random(trip_seed)
        direction = "forward" if i % 2 == 0 else "reverse"

        # Build chainages along corridor
        chainages: list[float] = []
        d = 0.0
        while d <= total_len:
            chainages.append(round(d, 2))
            d += spacing_m
        if chainages[-1] < total_len:
            chainages.append(round(total_len, 2))
        if direction == "reverse":
            chainages.reverse()

        current_time = base_time + timedelta(minutes=i * 20)
        points: list[dict[str, Any]] = []

        for idx, ch in enumerate(chainages):
            in_section = any(s_start <= ch <= s_end for s_start, s_end, _ in sec_ranges)
            target_speed = village_slowdown if in_section else base_cruise
            speed_kmh = round(
                max(15.0, target_speed + trip_rng.uniform(-noise_kmh, noise_kmh)),
                2,
            )

            if idx > 0:
                dist_step = abs(chainages[idx] - chainages[idx - 1])
                avg_mps = max(1.0, (speed_kmh * 1000.0) / 3600.0)
                current_time += timedelta(seconds=dist_step / avg_mps)

            pt_utm = centreline_utm.interpolate(ch)
            lon, lat = to_wgs84.transform(pt_utm.x, pt_utm.y)
            points.append(
                {
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "chainage_m": ch,
                    "speed_kmh": speed_kmh,
                    "timestamp": current_time.isoformat(),
                    "source": "simulated",
                }
            )

        trip = SimulatedTrip.objects.create(
            corridor=corridor,
            seed=trip_seed,
            direction=direction,
            source="simulated",
            speed_profile={
                "base_cruise_kmh": base_cruise,
                "village_slowdown_kmh": village_slowdown,
                "speed_noise_kmh": noise_kmh,
                "point_spacing_m": spacing_m,
                "note": "SIMULATED speed profile for demonstration only; does not represent actual traffic.",
            },
            points=points,
        )
        _compute_and_save_pass_stats(trip, sections)
        created_trips.append(trip)

    return created_trips


def _compute_and_save_pass_stats(trip: SimulatedTrip, sections: list[RoadSection]) -> None:
    """Compute per-section pass statistics for a simulated trip."""
    for sec in sections:
        pts_in_sec = [
            p for p in trip.points if sec.start_m <= p["chainage_m"] <= sec.end_m
        ]
        if not pts_in_sec:
            continue
        speeds = [float(p["speed_kmh"]) for p in pts_in_sec]
        SectionPassStat.objects.create(
            trip=trip,
            section=sec,
            direction=trip.direction,
            entry_speed_kmh=round(speeds[0], 2),
            mean_speed_kmh=round(statistics.mean(speeds), 2),
            median_speed_kmh=round(statistics.median(speeds), 2),
            min_speed_kmh=round(min(speeds), 2),
            max_speed_kmh=round(max(speeds), 2),
            n_observations=len(speeds),
            n_passes=1,
            entry_timestamp=pts_in_sec[0]["timestamp"],
            source="simulated",
        )


def aggregate_section_speed_stats(
    pass_stats: list[SectionPassStat] | list[dict[str, Any]],
    p85_min_sample: int = 15,
) -> dict[str, Any]:
    """
    Aggregate speed statistics across independent passes.
    - Reports P85 ONLY if n_passes >= p85_min_sample (15).
    - Otherwise returns mean, median, max, min with 'insufficient sample - indicative only'.
    - Never calculates P85 from individual GPS points.
    """
    if not pass_stats:
        return {
            "n_passes": 0,
            "n_observations": 0,
            "p85_kmh": None,
            "mean_kmh": None,
            "median_kmh": None,
            "min_kmh": None,
            "max_kmh": None,
            "data_source": "NO_SPEED_DATA",
            "flag": "no speed data",
        }

    def _get(item: Any, key: str) -> Any:
        return item[key] if isinstance(item, dict) else getattr(item, key)

    n_passes = sum(int(_get(p, "n_passes")) for p in pass_stats)
    n_obs = sum(int(_get(p, "n_observations")) for p in pass_stats)
    pass_means = [float(_get(p, "mean_speed_kmh")) for p in pass_stats]
    pass_mins = [float(_get(p, "min_speed_kmh")) for p in pass_stats]
    pass_maxs = [float(_get(p, "max_speed_kmh")) for p in pass_stats]

    mean_kmh = round(statistics.mean(pass_means), 2)
    median_kmh = round(statistics.median(pass_means), 2)
    min_kmh = round(min(pass_mins), 2)
    max_kmh = round(max(pass_maxs), 2)

    if n_passes >= p85_min_sample:
        p85_kmh = round(_percentile(sorted(pass_means), 85.0), 2)
        flag = "SIMULATED_DATA_P85_AVAILABLE"
    else:
        p85_kmh = None
        flag = "insufficient sample - indicative only"

    return {
        "n_passes": n_passes,
        "n_observations": n_obs,
        "p85_kmh": p85_kmh,
        "mean_kmh": mean_kmh,
        "median_kmh": median_kmh,
        "min_kmh": min_kmh,
        "max_kmh": max_kmh,
        "data_source": "SIMULATED",
        "flag": flag,
    }
