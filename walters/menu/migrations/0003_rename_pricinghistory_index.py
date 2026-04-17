from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0002_pricinghistory_applied_at_index"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="pricinghistory",
            new_name="menu_pricin_applied_7f9cb6_idx",
            old_name="menu_pricin_applied_407b71_idx",
        ),
    ]
