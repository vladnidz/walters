from http import HTTPStatus

from rest_framework import permissions
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from walters.users.models import UserRole
from walters.users.serializers import LoginSerializer
from walters.users.serializers import RegisterSerializer
from walters.users.serializers import StaffCreateSerializer
from walters.users.serializers import UserSerializer


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            error_detail = serializer.errors.get("detail")
            if error_detail:
                return Response({"detail": error_detail[0]}, status=HTTPStatus.CONFLICT)
            if "username" in serializer.errors or "email" in serializer.errors:
                detail = "Username or email already exists"
                return Response({"detail": detail}, status=HTTPStatus.CONFLICT)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(
                {"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED
            )
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "role": user.role,
                },
                "redirect_url": user.redirect_url,
            }
        )


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ManagerStaffCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if request.user.role != UserRole.MANAGER:
            return Response(
                {"detail": "Only managers can create staff"},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = StaffCreateSerializer(data=request.data)
        if not serializer.is_valid():
            error_detail = serializer.errors.get("detail")
            if error_detail:
                return Response({"detail": error_detail[0]}, status=HTTPStatus.CONFLICT)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        return Response(
            {
                "id": user.id,
                "username": user.username,
                "role": user.role,
            },
            status=status.HTTP_201_CREATED,
        )
