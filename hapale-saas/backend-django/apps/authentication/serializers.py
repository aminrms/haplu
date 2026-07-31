from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.authentication.models import Profile

User = get_user_model()


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["full_name", "company", "bio", "avatar_url"]
        read_only_fields = ["avatar_url"]


class RegisterSerializer(serializers.ModelSerializer):
    password_confirm = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["email", "username", "password", "password_confirm", "full_name", "company"]
        extra_kwargs = {
            "password": {"write_only": True},
            "full_name": {"required": False},
            "company": {"required": False},
        }

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        user = User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        Profile.objects.create(
            user=user,
            full_name=validated_data.get("full_name", ""),
            company=validated_data.get("company", ""),
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate(self, attrs):
        from rest_framework_simplejwt.tokens import RefreshToken
        try:
            token = RefreshToken(attrs["refresh"])
        except Exception:
            raise serializers.ValidationError("Invalid token.")
        return {"token": str(token.access_token)}


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "company", "role", "created_at"]
        read_only_fields = ["id", "email", "created_at"]


class UserProfileSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(source="profile", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "company", "role", "profile", "created_at"]
        read_only_fields = ["id", "email", "created_at"]
