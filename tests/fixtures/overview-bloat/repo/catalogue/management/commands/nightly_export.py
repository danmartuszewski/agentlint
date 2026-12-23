from django.core.management.base import BaseCommand

from catalogue.models import MuseumObject
from legacy.marc import to_marc


class Command(BaseCommand):
    help = "Write every object in MARC format for the library network."

    def handle(self, *args, **options):
        for item in MuseumObject.objects.order_by("pk"):
            self.stdout.write(to_marc(item.number, item.title))
