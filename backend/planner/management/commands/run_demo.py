import json
from django.conf import settings
from django.core.management.base import BaseCommand

from config.planning_config import load_planning_config
from planner.services.priority import rank_corridor_sections
from planner.services.replay import replay_trip
from planner.services.trips import generate_simulated_trips
from planner.services.zones import generate_alert_zones_for_corridor, zones_to_geojson
from planner.views import build_corridor_pipeline


class Command(BaseCommand):
    help = "Run full offline end-to-end demo from cached OSM data without network access."

    def handle(self, *args, **options):
        cfg = load_planning_config()

        # 1. Corridor + 2. Sections + initial ranking (no speed data)
        corridor, sections = build_corridor_pipeline()
        self.stdout.write(
            f"[1-2] Corridor #{corridor.id}: {corridor.name} | {corridor.length_m:.1f} m | "
            f"EPSG:{corridor.utm_epsg} | {len(sections)} sections"
        )

        # 3. Simulated trips + updated ranking
        trips = generate_simulated_trips(corridor, sections, cfg, seed=42, count=3)
        ranked = rank_corridor_sections(sections, cfg)
        self.stdout.write(f"[3] Simulated {len(trips)} trips (source=simulated). Top ranked section:")
        if ranked:
            top = ranked[0]
            self.stdout.write(
                f"    #{top.priority_rank} {top.section_code} {top.name} ({top.section_class}) "
                f"score={top.priority_score} ref_speed={top.reference_speed_kmh} km/h"
            )

        # 4. Alert zones
        zones = generate_alert_zones_for_corridor(corridor, ranked, cfg)
        self.stdout.write(f"[4] Generated {len(zones)} direction-specific alert zones.")

        # 5. GeoJSON export
        fc = zones_to_geojson(corridor, zones)
        settings.DEMO_DIR.mkdir(parents=True, exist_ok=True)
        geojson_path = settings.DEMO_DIR / "zones.geojson"
        with open(geojson_path, "w", encoding="utf-8") as f:
            json.dump(fc, f, indent=2)
        self.stdout.write(f"[5] Exported GeoJSON FeatureCollection ({len(fc['features'])} features) -> {geojson_path}")

        # 6. Replay
        replay_res = replay_trip(trips[0], zones, cfg, time_shift="19:00")
        replay_path = settings.DEMO_DIR / "replay.json"
        with open(replay_path, "w", encoding="utf-8") as f:
            json.dump(replay_res, f, indent=2)
        self.stdout.write(
            f"[6] Replay Trip #{trips[0].id} (time_shift=19:00): "
            f"{replay_res['alerts_fired_count']}/{replay_res['events_count']} alerts fired -> {replay_path}"
        )
        self.stdout.write(self.style.SUCCESS("Offline demo completed successfully."))
