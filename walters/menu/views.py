from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .ai import get_recommendations
from .models import MenuItem


class MenuItemListView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = MenuItem.objects.filter(available=True)
        search = request.query_params.get("search", "").strip()
        category = request.query_params.get("category", "").strip()
        if search:
            items = items.filter(name__icontains=search)
        if category:
            items = items.filter(category__iexact=category)
        return Response(
            [
                {
                    "id": item.id,
                    "name": item.name,
                    "description": item.description,
                    "price": str(item.price),
                    "category": item.category,
                    "image_url": item.image_url,
                    "available": item.available,
                }
                for item in items
            ],
        )

    def post(self, request):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can create menu items"},
                status=status.HTTP_403_FORBIDDEN,
            )

        item = MenuItem.objects.create(
            name=request.data.get("name"),
            description=request.data.get("description", ""),
            price=request.data.get("price"),
            category=request.data.get("category"),
            image_url=request.data.get("image_url", ""),
        )
        return Response(
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": str(item.price),
                "category": item.category,
                "image_url": item.image_url,
            },
            status=status.HTTP_201_CREATED,
        )


class MenuItemDetailView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def _get_item(self, pk):
        try:
            return MenuItem.objects.get(pk=pk)
        except MenuItem.DoesNotExist:
            return None

    def get(self, request, pk):
        item = self._get_item(pk)
        if not item:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": str(item.price),
                "category": item.category,
                "image_url": item.image_url,
                "available": item.available,
            },
        )

    def patch(self, request, pk):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can edit menu items"},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = self._get_item(pk)
        if not item:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)

        for field in [
            "name",
            "description",
            "price",
            "category",
            "image_url",
            "available",
        ]:
            if field in request.data:
                setattr(item, field, request.data[field])
        item.save()
        return Response(
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": str(item.price),
                "category": item.category,
                "image_url": item.image_url,
                "available": item.available,
            },
        )

    def delete(self, request, pk):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can delete menu items"},
                status=status.HTTP_403_FORBIDDEN,
            )
        item = self._get_item(pk)
        if not item:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)

        item.available = False
        item.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecommendationsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != "customer":
            return Response(
                {"detail": "Only customers get recommendations"},
                status=status.HTTP_403_FORBIDDEN,
            )

        available_items = MenuItem.objects.filter(available=True)
        recs = get_recommendations(request.user, available_items)

        formatted_recs = []
        for r in recs:
            if isinstance(r, MenuItem):
                formatted_recs.append(
                    {
                        "id": r.id,
                        "name": r.name,
                        "price": str(r.price),
                        "reason": "Popular item",
                    },
                )
            else:
                formatted_recs.append(r)

        specials = [
            {"id": mi.id, "name": mi.name, "price": str(mi.price)}
            for mi in available_items[:2]
        ]

        return Response({"recommendations": formatted_recs, "daily_specials": specials})
