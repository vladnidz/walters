from django.db import migrations
from django.db import models


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0001_initial"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="pricinghistory",
            index=models.Index(
                fields=["applied_at"], name="menu_pricin_applied_407b71_idx"
            ),
        ),
    ]
