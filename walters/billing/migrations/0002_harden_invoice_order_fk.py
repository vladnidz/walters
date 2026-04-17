from django.db import migrations
from django.db import models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0003_harden_data_integrity"),
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="invoice",
            name="order",
            field=models.OneToOneField(
                on_delete=models.deletion.PROTECT,
                related_name="invoice",
                to="orders.order",
            ),
        ),
    ]
