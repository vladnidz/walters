from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import MenuItem
from .ai import get_recommendations

class RecommendationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'customer':
            return Response({"detail": "Only customers get recommendations"}, status=403)
        available_items = MenuItem.objects.filter(available=True)
        recs = get_recommendations(request.user, available_items)
        
        # Format the fallback correctly if it returned MenuItem instances
        formatted_recs = []
        for r in recs:
            if isinstance(r, MenuItem):
                formatted_recs.append({
                    "id": r.id, 
                    "name": r.name, 
                    "price": r.price, 
                    "reason": "Popular item"
                })
            else:
                formatted_recs.append(r)
                
        # Mock daily specials as requested
        specials = [{"id": mi.id, "name": mi.name, "price": mi.price} for mi in available_items[:2]]
        
        return Response({
            "recommendations": formatted_recs,
            "daily_specials": specials
        })
