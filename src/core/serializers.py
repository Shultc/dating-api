from django.db.models import Count, Q
from rest_framework import serializers
from .models import (
    KIND_CHOICES, Invitation, Like, Message, Profile, ProfilePhoto, User, ViewHistory,
)
from .validators import (
    validate_age, validate_city, validate_gender, validate_image_file,
    validate_interests, validate_status,
)
from dj_rest_auth.registration.serializers import RegisterSerializer as BaseRegisterSerializer
class RegisterSerializer(BaseRegisterSerializer):
    username = None

class UserReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("email", "avatar", "created_at")

class ProfilePhotoReadSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    class Meta:
        model = ProfilePhoto
        fields = ("id", "image_url", "is_main", "created_at")
    def get_image_url(self, obj):
        return obj.image.url if obj.image else ""

class ProfileListSerializer(serializers.ModelSerializer):
    age = serializers.SerializerMethodField()
    likes_count = serializers.IntegerField(read_only=True)
    main_photo = serializers.SerializerMethodField()
    class Meta:
        model = Profile
        fields = ("id", "full_name", "gender", "age", "city", "status", "likes_count", "main_photo")
    def get_age(self, obj):
        return obj.age
    def get_main_photo(self, obj):
        for p in obj.photos.all():
            if p.is_main and p.image:
                return p.image.url
        first = obj.photos.first()
        return first.image.url if first and first.image else ""

class ProfileDetailSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    photos = ProfilePhotoReadSerializer(many=True, read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    class Meta:
        model = Profile
        fields = ("id", "email", "full_name", "gender", "age", "city", "interests", "status", "privacy", "likes_count", "photos", "updated_at")
    def validate_birth_date(self, value): validate_age(value); return value
    def validate_gender(self, value): validate_gender(value); return value
    def validate_status(self, value): validate_status(value); return value
    def validate_city(self, value): validate_city(value); return value
    def validate_interests(self, value): validate_interests(value); return value
    def validate_privacy(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("privacy - объект")
        return value

class ProfilePhotoWriteSerializer(serializers.ModelSerializer):
    image = serializers.FileField()
    class Meta:
        model = ProfilePhoto
        fields = ("image", "is_main")
    def validate_image(self, value):
        validate_image_file(value)
        return value

class LikeSerializer(serializers.ModelSerializer):
    to_user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    class Meta:
        model = Like
        fields = ("to_user", "value", "created_at")
        read_only_fields = ("created_at",)
    def validate_to_user(self, value):
        if value == self.context["request"].user:
            raise serializers.ValidationError("Нельзя лайкать самого себя.")
        return value
    def validate_value(self, value):
        if not isinstance(value, bool):
            raise serializers.ValidationError("value - true (лайк) или false (дизлайк).")
        return value

class ViewHistorySerializer(serializers.ModelSerializer):
    viewed = serializers.PrimaryKeyRelatedField(queryset=Profile.objects.all())
    class Meta:
        model = ViewHistory
        fields = ("viewed", "viewed_at")
        read_only_fields = ("viewed_at",)

class InvitationSerializer(serializers.ModelSerializer):
    to_user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    class Meta:
        model = Invitation
        fields = ("to_user", "kind", "status", "created_at")
        read_only_fields = ("status", "created_at")
    def validate(self, attrs):
        request_user = self.context["request"].user
        to_user = attrs["to_user"]
        kind = attrs.get("kind", "date")
        if to_user == request_user:
            raise serializers.ValidationError("Нельзя пригласить самого себя.")
        if kind not in dict(KIND_CHOICES):
            raise serializers.ValidationError("kind: date | contact.")
        if not Like.objects.filter(from_user=to_user, to_user=request_user, value=True).exists():
            raise serializers.ValidationError("Приглашение возможно только при взаимном лайке (пользователь должен лайкнуть вас).")
        if Invitation.objects.filter(from_user=request_user, to_user=to_user, kind=kind).exists():
            raise serializers.ValidationError("Такое приглашение уже отправлено.")
        return attrs

class MessageSerializer(serializers.ModelSerializer):
    from_email = serializers.CharField(source="from_user.email", read_only=True)
    class Meta:
        model = Message
        fields = ("id", "from_email", "text", "is_read", "sent_at")
        read_only_fields = ("is_read", "sent_at")