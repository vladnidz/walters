from django.db import migrations
from django.db import models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[
                    ("customer", "Customer"),
                    ("kitchen", "Kitchen Staff"),
                    ("waiter", "Waiter"),
                    ("manager", "Manager"),
                ],
                default="customer",
                max_length=20,
                verbose_name="Role",
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="phone_number",
            field=models.CharField(
                blank=True,
                max_length=30,
                verbose_name="Phone Number",
            ),
        ),
    ]
