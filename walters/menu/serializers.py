from rest_framework import serializers

from walters.menu.models import MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = [
            "id",
            "name",
            "description",
            "price",
            "category",
            "image_url",
            "available",
            "popularity",
        ]
        read_only_fields = ["id", "popularity"]
