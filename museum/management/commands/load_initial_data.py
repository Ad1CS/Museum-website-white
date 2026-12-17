import json

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

FIXTURE = settings.BASE_DIR / 'initial_data.json'
# Single-row settings tables that migrations create on their own; a row there does
# not mean the site has content yet.
SINGLETONS = {'about.aboutpage', 'mapblock.mapsettings'}


class Command(BaseCommand):
    help = (
        'Load initial_data.json into a new, empty database. Does nothing once the site '
        'has content (funds, items, albums, staff, buildings, news), so a deploy never '
        'overwrites what was added or edited in the admin.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--force', action='store_true',
            help='Load even if content exists (rows with the same IDs are overwritten).',
        )

    def handle(self, *args, force=False, **options):
        with open(FIXTURE, encoding='utf-8') as f:
            labels = sorted({obj['model'] for obj in json.load(f)})

        filled = [
            label for label in labels
            if label not in SINGLETONS and apps.get_model(label).objects.exists()
        ]
        if filled and not force:
            self.stdout.write(
                f'Skipping {FIXTURE.name}: the database already has content ({", ".join(filled)}).'
            )
            return

        call_command('loaddata', str(FIXTURE), verbosity=options['verbosity'])
