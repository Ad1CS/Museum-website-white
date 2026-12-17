from django.db import migrations, models


def split_departments(apps, schema_editor):
    members = apps.get_model('staff', 'StaffMember').objects.using(schema_editor.connection.alias)
    for role in ('role', 'role2', 'role3'):
        for member in members.exclude(**{role: ''}).iterator():
            lines = [line.strip() for line in getattr(member, role).splitlines() if line.strip()]
            if len(lines) > 1:
                members.filter(pk=member.pk).update(**{role: lines[0], role + '_department': ' '.join(lines[1:])})


class Migration(migrations.Migration):
    dependencies = [('staff', '0004_staffmember_card_id')]
    operations = [
        migrations.AddField(
            model_name='staffmember',
            name=role + '_department',
            field=models.CharField('Подразделение', max_length=300, blank=True),
        )
        for role in ('role', 'role2', 'role3')
    ] + [migrations.RunPython(split_departments)]
