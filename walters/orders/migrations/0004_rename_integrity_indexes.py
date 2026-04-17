from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0003_harden_data_integrity"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="order",
            new_name="orders_orde_status_c6dd84_idx",
            old_name="orders_orde_status_0be6e6_idx",
        ),
        migrations.RenameIndex(
            model_name="order",
            new_name="orders_orde_custome_59b6fb_idx",
            old_name="orders_orde_custome_b31b0f_idx",
        ),
        migrations.RenameIndex(
            model_name="orderitem",
            new_name="orders_orde_order_i_5d347b_idx",
            old_name="orders_orde_order_i_a72074_idx",
        ),
        migrations.RenameIndex(
            model_name="table",
            new_name="orders_tabl_status_894af4_idx",
            old_name="orders_tabl_status_07b71c_idx",
        ),
    ]
