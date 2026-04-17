from django.contrib.auth import authenticate
from rest_framework import serializers

from walters.users.models import User
from walters.users.models import UserRole


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "role"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "phone", "password", "role"]
        read_only_fields = ["id", "role"]

    def validate(self, attrs):
        username = attrs["username"]
        email = attrs["email"]
        if (
            User.objects.filter(username=username).exists()
            or User.objects.filter(email=email).exists()
        ):
            raise serializers.ValidationError(
                {"detail": "Username or email already exists"},
                code="conflict",
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=password,
            phone=validated_data.get("phone", ""),
            role=UserRole.CUSTOMER,
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        request = self.context.get("request")
        user = authenticate(
            request=request,
            username=attrs["username"],
            password=attrs["password"],
        )
        if user is None:
            raise serializers.ValidationError({"detail": "Invalid credentials"})
        attrs["user"] = user
        return attrs


class StaffCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "phone", "password", "role"]
        read_only_fields = ["id"]

    def validate_role(self, value):
        if value == UserRole.CUSTOMER:
            message = "Staff role is required"
            raise serializers.ValidationError(message)
        return value

    def validate(self, attrs):
        username = attrs["username"]
        email = attrs["email"]
        if (
            User.objects.filter(username=username).exists()
            or User.objects.filter(email=email).exists()
        ):
            raise serializers.ValidationError(
                {"detail": "Username or email already exists"},
                code="conflict",
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)
