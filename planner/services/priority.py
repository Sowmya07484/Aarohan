"""Transparent priority scoring and ranking for road sections."""
from datetime import datetime
from typing import Any

from planner.models import RoadSection, SectionPassStat
from planner.services.trips import aggregate_section_speed_stats


def _in_active_window(timestamp_iso: str, start_hhmm: str, end_hhmm: str) -> bool:
    try:
        dt = datetime.fromisoformat(timestamp_iso)
    except ValueError:
        return False
    t_str = dt.strftime("%H:%M")
    return start_hhmm <= t_str <= end_hhmm


def compute_priority_for_section(
    exposure_score: float,
    reference_speed_kmh: int,
    pass_stats: list[SectionPassStat] | list[dict[str, Any]],
    config: dict[str, Any],
) -> dict[str, Any]:
    """
    Compute transparent priority score:
      priority_score = exposure_component * speed_gap_factor * time_window_weight
    """
    p85_min = int(config.get("p85_min_sample", 15))
    agg = aggregate_section_speed_stats(pass_stats, p85_min_sample=p85_min)
    tw_weights = config.get("time_window_weights", {})
    active_win = config.get("active_window", {"start": "18:00", "end": "22:00"})

    exposure_component = round(float(exposure_score), 3)

    if agg["n_passes"] == 0:
        speed_gap_kmh = None
        speed_gap_factor = 1.0
        time_window_weight = float(tw_weights.get("no_speed_data", 1.0))
        priority_score = round(exposure_component * speed_gap_factor * time_window_weight, 3)
        return {
            "exposure_score": exposure_component,
            "exposure_component": exposure_component,
            "reference_speed_kmh": reference_speed_kmh,
            "observed_mean_kmh": None,
            "observed_p85_kmh": None,
            "speed_gap_kmh": speed_gap_kmh,
            "speed_gap_factor": speed_gap_factor,
            "time_window_weight": time_window_weight,
            "final_score": priority_score,
            "data_source_flag": "no speed data",
            "speed_sample_flag": "no speed data",
            "n_passes": 0,
            "n_observations": 0,
            "simulated_contribution": False,
        }

    observed_ref = agg["p85_kmh"] if agg["p85_kmh"] is not None else agg["mean_kmh"]
    speed_gap_kmh = round(max(0.0, float(observed_ref) - float(reference_speed_kmh)), 2)
    speed_gap_factor = round(1.0 + (speed_gap_kmh / float(reference_speed_kmh)), 4)

    # Check if any simulated pass entered during the active window
    any_active = False
    for p in pass_stats:
        ts = p["entry_timestamp"] if isinstance(p, dict) else p.entry_timestamp
        if _in_active_window(ts, active_win["start"], active_win["end"]):
            any_active = True
            break

    time_window_weight = float(
        tw_weights.get("active_window", 1.25)
        if any_active
        else tw_weights.get("outside_window", 1.0)
    )
    priority_score = round(exposure_component * speed_gap_factor * time_window_weight, 3)

    return {
        "exposure_score": exposure_component,
        "exposure_component": exposure_component,
        "reference_speed_kmh": reference_speed_kmh,
        "observed_mean_kmh": agg["mean_kmh"],
        "observed_p85_kmh": agg["p85_kmh"],
        "speed_gap_kmh": speed_gap_kmh,
        "speed_gap_factor": speed_gap_factor,
        "time_window_weight": time_window_weight,
        "final_score": priority_score,
        "data_source_flag": "SIMULATED",
        "speed_sample_flag": agg["flag"],
        "n_passes": agg["n_passes"],
        "n_observations": agg["n_observations"],
        "simulated_contribution": True,
        "simulated_note": "Speed gap and time-window weight derived from SIMULATED trips only.",
    }


def rank_corridor_sections(sections: list[RoadSection], config: dict[str, Any]) -> list[RoadSection]:
    """Recompute priority scores and assign 1-based priority_rank for all sections."""
    scored: list[tuple[RoadSection, dict[str, Any]]] = []
    for sec in sections:
        passes = list(sec.pass_stats.all())
        breakdown = compute_priority_for_section(
            exposure_score=sec.exposure_score,
            reference_speed_kmh=sec.reference_speed_kmh,
            pass_stats=passes,
            config=config,
        )
        scored.append((sec, breakdown))

    scored.sort(
        key=lambda item: (
            -item[1]["final_score"],
            -item[0].exposure_score,
            item[0].start_m,
        )
    )

    for rank, (sec, breakdown) in enumerate(scored, start=1):
        sec.priority_score = breakdown["final_score"]
        sec.priority_rank = rank
        sec.priority_breakdown = breakdown
        # Update data quality flags cleanly
        flags = [f for f in sec.data_quality_flags if f not in {"no_speed_data", "simulated_speed_data", "insufficient sample - indicative only"}]
        if breakdown["data_source_flag"] == "no speed data":
            flags.append("no_speed_data")
        else:
            flags.append("simulated_speed_data")
            if breakdown["speed_sample_flag"] == "insufficient sample - indicative only":
                flags.append("insufficient sample - indicative only")
        sec.data_quality_flags = flags
        sec.save()

    return [sec for sec, _ in scored]
