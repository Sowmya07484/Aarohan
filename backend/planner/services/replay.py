"""Replay a simulated trip against direction-specific alert zones."""
from datetime import datetime, timedelta
from typing import Any

from planner.models import AlertZone, SimulatedTrip


def _parse_hhmm(hhmm: str) -> tuple[int, int]:
    parts = hhmm.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid HH:MM time format: {hhmm}")
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Invalid HH:MM values: {hhmm}")
    return hour, minute


def _in_active_window(dt: datetime, start_hhmm: str, end_hhmm: str) -> bool:
    t_str = dt.strftime("%H:%M")
    return start_hhmm <= t_str <= end_hhmm


def replay_trip(
    trip: SimulatedTrip,
    zones: list[AlertZone],
    config: dict[str, Any],
    time_shift: str | None = None,
) -> dict[str, Any]:
    """
    Replay a simulated trip, evaluating lead-in zone entry, active window (18:00-22:00),
    repeat-alert suppression, alert firing, speed at alert, speed at section entry,
    and minimum speed inside section.
    """
    points = trip.points or []
    if not points:
        raise ValueError(f"Trip {trip.id} has no points to replay.")

    active_win = config.get("active_window", {"start": "18:00", "end": "22:00"})
    suppression_minutes = int(config.get("repeat_alert_suppression_minutes", 30))

    orig_start = datetime.fromisoformat(points[0]["timestamp"])
    delta = timedelta(0)
    time_shifted = False
    if time_shift:
        hh, mm = _parse_hhmm(time_shift)
        shifted_start = orig_start.replace(hour=hh, minute=mm, second=0, microsecond=0)
        delta = shifted_start - orig_start
        time_shifted = True

    shifted_points = []
    for p in points:
        dt = datetime.fromisoformat(p["timestamp"]) + delta
        shifted_points.append({**p, "eval_dt": dt, "eval_timestamp": dt.isoformat()})

    dir_zones = [z for z in zones if z.direction == trip.direction]
    dir_zones.sort(
        key=lambda z: z.lead_in_start_m if trip.direction == "forward" else -z.lead_in_start_m
    )

    last_alert_by_zone: dict[int, datetime] = {}
    events: list[dict[str, Any]] = []

    for zone in dir_zones:
        sec = zone.section
        if trip.direction == "forward":
            in_lead_in = lambda ch: zone.lead_in_start_m <= ch <= sec.end_m
        else:
            in_lead_in = lambda ch: sec.start_m <= ch <= zone.lead_in_start_m

        lead_in_pts = [p for p in shifted_points if in_lead_in(float(p["chainage_m"]))]
        if not lead_in_pts:
            continue

        first_entry = lead_in_pts[0]
        entry_dt: datetime = first_entry["eval_dt"]
        active_met = _in_active_window(entry_dt, active_win["start"], active_win["end"])

        prev_alert_dt = last_alert_by_zone.get(zone.id)
        suppressed = False
        if prev_alert_dt is not None:
            if (entry_dt - prev_alert_dt) < timedelta(minutes=suppression_minutes):
                suppressed = True

        fired = active_met and not suppressed
        if fired:
            last_alert_by_zone[zone.id] = entry_dt
            reason = "Alert fired: lead-in zone entered within active window."
        elif suppressed:
            reason = f"Alert suppressed: repeat alert within {suppression_minutes} minutes."
        else:
            reason = f"No alert: outside active window ({active_win['start']}-{active_win['end']})."

        sec_pts = [
            p for p in shifted_points if sec.start_m <= float(p["chainage_m"]) <= sec.end_m
        ]
        speed_at_section_entry = float(sec_pts[0]["speed_kmh"]) if sec_pts else None
        min_speed_inside = (
            min(float(p["speed_kmh"]) for p in sec_pts) if sec_pts else None
        )

        event: dict[str, Any] = {
            "zone_id": zone.id,
            "section_id": sec.section_code,
            "section_name": sec.name,
            "direction": trip.direction,
            "first_lead_in_entry": {
                "chainage_m": first_entry["chainage_m"],
                "timestamp": first_entry["eval_timestamp"],
                "speed_kmh": first_entry["speed_kmh"],
                "source": "simulated",
            },
            "active_window": f"{active_win['start']}-{active_win['end']}",
            "active_window_met": active_met,
            "suppressed": suppressed,
            "alert_event": {
                "fired": fired,
                "reason": reason,
                "timestamp": first_entry["eval_timestamp"] if fired else None,
                "reference_speed_kmh": zone.reference_speed_kmh,
                "message_en": zone.message_en if fired else None,
                "message_hi": zone.message_hi if fired else None,
            },
            "speed_at_alert_kmh": first_entry["speed_kmh"] if fired else None,
            "speed_at_section_entry_kmh": speed_at_section_entry,
            "min_speed_inside_section_kmh": min_speed_inside,
            "data_source": "SIMULATED",
        }
        if time_shifted:
            event["time_shift_flag"] = "TIME-SHIFTED FOR DEMO"
        events.append(event)

    response: dict[str, Any] = {
        "trip_id": trip.id,
        "corridor_id": trip.corridor_id,
        "direction": trip.direction,
        "seed": trip.seed,
        "source": "simulated",
        "data_source_label": "SIMULATED - Synthetic vehicle trajectory for planning demonstration only",
        "time_shifted": time_shifted,
        "requested_time_shift": time_shift,
        "events_count": len(events),
        "alerts_fired_count": sum(1 for e in events if e["alert_event"]["fired"]),
        "events": events,
    }
    if time_shifted:
        response["demo_notice"] = "TIME-SHIFTED FOR DEMO"
    return response
