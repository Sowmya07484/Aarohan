from django.core.management.base import BaseCommand, CommandError

from config.planning_config import load_planning_config
from planner.models import Corridor
from planner.services.priority import rank_corridor_sections
from planner.services.trips import generate_simulated_trips


class Command(BaseCommand):
    help = "Generate deterministic simulated trips along the latest (or specified) corridor."

    def add_arguments(self, parser):
        parser.add_argument("--corridor-id", type=int, default=None)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--count", type=int, default=3)

    def handle(self, *args, **options):
        cid = options.get("corridor_id")
        corridor = Corridor.objects.get(id=cid) if cid else Corridor.objects.order_by("-id").first()
        if corridor is None:
            raise CommandError("No corridor found. Run build_corridor first.")

        cfg = load_planning_config()
        sections = list(corridor.sections.all())
        trips = generate_simulated_trips(
            corridor=corridor,
            sections=sections,
            config=cfg,
            seed=options["seed"],
            count=options["count"],
        )
        rank_corridor_sections(sections, cfg)
        self.stdout.write(
            self.style.SUCCESS(
                f"Generated {len(trips)} SIMULATED trips (seed={options['seed']}) for corridor #{corridor.id}."
            )
        )
