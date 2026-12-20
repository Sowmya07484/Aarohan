from django.core.management.base import BaseCommand

from planner.views import build_corridor_pipeline


class Command(BaseCommand):
    help = "Build corridor and identify village-exposed road sections from cached OSM data."

    def add_arguments(self, parser):
        parser.add_argument("--name", type=str, default=None, help="Corridor name")
        parser.add_argument("--ref", type=str, default=None, help="OSM road reference (e.g., NH44)")

    def handle(self, *args, **options):
        corridor, sections = build_corridor_pipeline(
            name=options.get("name"),
            ref=options.get("ref"),
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Built corridor #{corridor.id}: {corridor.name} ({corridor.length_m:.1f} m, "
                f"EPSG:{corridor.utm_epsg}), {len(sections)} sections identified."
            )
        )
