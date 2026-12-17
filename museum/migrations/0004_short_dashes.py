from django.db import migrations
from django.db.models import F, Q, Value
from django.db.models.functions import Replace


def shorten_dashes(apps, schema_editor):
    fields = {
        'fond.FondItem': ('title', 'creation_date_text'),
        'fond.Fund': ('description',),
        'gallery.Album': ('title',),
        'gallery.GalleryPeriod': ('date_range',),
        'mapblock.Building': ('description',),
        'news.NewsPost': ('body',),
        'staff.StaffMember': ('years_worked', 'years_of_life', 'role_years', 'role2_years', 'role3_years'),
    }
    for model_name, names in fields.items():
        records = apps.get_model(model_name).objects.using(schema_editor.connection.alias)
        for name in names:
            matches = Q()
            text = F(name)
            for dash in ('\u2013', '\u2014', '\u2015'):
                matches |= Q(**{f'{name}__contains': dash})
                text = Replace(text, Value(dash), Value('-'))
            records.filter(matches).update(**{name: text})


class Migration(migrations.Migration):
    dependencies = [
        ('museum', '0003_home_background_slideshow'),
        ('fond', '0009_short_dashes'),
        ('gallery', '0006_backfill_gallery_card_codes'),
        ('mapblock', '0021_short_dashes'),
        ('news', '0002_alter_newspost_published'),
        ('staff', '0006_staffbackground'),
    ]

    operations = [migrations.RunPython(shorten_dashes, migrations.RunPython.noop)]
