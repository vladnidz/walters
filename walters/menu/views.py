from rest_framework import filters
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from walters.menu.ai import get_recommendations
from walters.menu.models import MenuItem
from walters.menu.serializers import MenuItemSerializer
from walters.users.permissions import IsManager


class MenuItemViewSet(viewsets.ModelViewSet):
    serializer_class = MenuItemSerializer
    queryset = MenuItem.objects.all()
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "category", "description"]

    def get_permissions(self):
        if self.action in {"create", "partial_update", "destroy", "update"}:
            return [IsManager()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get("category")
        available = self.request.query_params.get("available")
        if category:
            queryset = queryset.filter(category__iexact=category)
        if available is not None:
            queryset = queryset.filter(available=available.lower() == "true")
        return queryset

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[permissions.IsAuthenticated],
        url_path="recommendations",
    )
    def recommendations(self, request):
        if request.user.role != "customer":
            return Response(
                {"detail": "Only customers get recommendations"},
                status=status.HTTP_403_FORBIDDEN,
            )
        recommendations = get_recommendations(
            request.user, self.get_queryset().filter(available=True)
        )
        daily_specials = MenuItemSerializer(
            self.get_queryset().filter(available=True)[:3], many=True
        ).data
        return Response(
            {"recommendations": recommendations, "daily_specials": daily_specials}
        )
