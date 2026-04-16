from django.db import migrations


def seed_tables(apps, schema_editor):
    table_model = apps.get_model("orders", "Table")
    for number in range(1, 11):
        table_model.objects.get_or_create(table_number=number)


def unseed_tables(apps, schema_editor):
    table_model = apps.get_model("orders", "Table")
    table_model.objects.filter(table_number__gte=1, table_number__lte=10).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_tables, unseed_tables),
    ]
