from django.db import migrations


def create_tables(apps, schema_editor):
    Table = apps.get_model("orders", "Table")
    for i in range(1, 11):
        Table.objects.get_or_create(table_number=i, defaults={"status": "free"})


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_tables, migrations.RunPython.noop),
    ]
