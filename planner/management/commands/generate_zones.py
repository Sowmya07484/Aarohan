from django.core.management.base import BaseCommand, CommandError

from config.planning_config import load_planning_config
from planner.models import Corridor
from planner.services.zones import generate_alert_zones_for_corridor


class Command(BaseCommand):
    help = "Generate direction-specific alert zones for the latest (or specified) corridor."

    def add_arguments(self, parser):
        parser.add_argument("--corridor-id", type=int, default=None)

    def handle(self, *args, **options):
        cid = options.get("corridor_id")
        corridor = Corridor.objects.get(id=cid) if cid else Corridor.objects.order_by("-id").first()
        if corridor is None:
            raise CommandError("No corridor found. Run build_corridor first.")

        cfg = load_planning_config()
        sections = list(corridor.sections.order_by("priority_rank", "start_m"))
        zones = generate_alert_zones_for_corridor(corridor, sections, cfg)
        self.stdout.write(
            self.style.SUCCESS(
                f"Generated {len(zones)} direction-specific alert zones for corridor #{corridor.id}."
            )
        )
