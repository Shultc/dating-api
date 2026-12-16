from datetime import date
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Invitation, Like, Message, Profile, ProfilePhoto, ViewHistory
from .serializers import (
    InvitationSerializer, LikeSerializer, MessageSerializer, ProfileDetailSerializer,
    ProfileListSerializer, ProfilePhotoWriteSerializer, UserReadSerializer,
    ViewHistorySerializer,
)

User = get_user_model()


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class RegisterView(viewsets.GenericViewSet):
    permission_classes = (AllowAny,)

    def create(self, request):
        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or ""
        full_name = (request.data.get("full_name") or "").strip()
        city = (request.data.get("city") or "").strip()
        if not email or "@" not in email:
            return Response({"email": "Некорректный email."}, status=status.HTTP_400_BAD_REQUEST)
        if len(password) < 8:
            return Response({"password": "Пароль - минимум 8 символов."}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email=email).exists():
            return Response({"email": "Такой email уже зарегистрирован."}, status=status.HTTP_409_CONFLICT)
        user = User(email=email)
        user.set_password(password)
        user.save()
        Profile.objects.create(user=user, full_name=full_name or email.split("@")[0], gender="other", birth_date="2000-01-01", city=city or "Не указан", status="search")
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)}, status=status.HTTP_201_CREATED)


class ProfileViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    queryset = Profile.objects.select_related("user").prefetch_related("photos").all()

    def get_serializer_class(self):
        return ProfileDetailSerializer if self.action in ("retrieve", "me", "update", "partial_update") else ProfileListSerializer

    def get_queryset(self):
        qs = self.queryset
        if self.action == "list":
            qs = qs.annotate(likes_count=Count("user__received_likes", filter=Q(user__received_likes__value=True)))
            p = self.request.query_params
            if p.get("gender"):
                qs = qs.filter(gender=p.get("gender"))
            if p.get("status"):
                qs = qs.filter(status=p.get("status"))
            if p.get("city"):
                qs = qs.filter(city__iexact=p.get("city"))
            if p.get("age_from") or p.get("age_to"):
                today = date.today()
                if (a := p.get("age_from")) and a.isdigit():
                    qs = qs.filter(birth_date__lte=today.replace(year=today.year - int(a)))
                if (a := p.get("age_to")) and a.isdigit():
                    qs = qs.filter(birth_date__gte=today.replace(year=today.year - int(a) - 1))
            qs = qs.order_by("-likes_count", "-updated_at")
        return qs

    @action(detail=False, methods=["get", "put", "patch"])
    def me(self, request):
        profile, _ = Profile.objects.select_related("user").prefetch_related("photos").get_or_create(
            user=request.user, defaults={"full_name": request.user.email.split("@")[0], "gender": "other", "birth_date": "2000-01-01", "city": "Не указан", "status": "search"})
        if request.method == "GET":
            return Response(ProfileDetailSerializer(profile).data)
        ser = ProfileDetailSerializer(profile, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    @action(detail=False, methods=["get"], url_path="random")
    def random_profile(self, request):
        qs = self.get_queryset().exclude(user=request.user)
        viewed_ids = list(ViewHistory.objects.filter(viewer=request.user).values_list("viewed_id", flat=True)[:500])
        if viewed_ids:
            qs = qs.exclude(id__in=viewed_ids)
        profile = qs.order_by("?").first()
        if profile is None:
            return Response({"detail": "По таким критериям никого нет."}, status=status.HTTP_404_NOT_FOUND)
        self._record_view(request.user, profile)
        return Response(ProfileDetailSerializer(profile).data)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.user_id != request.user.id:
            self._record_view(request.user, instance)
        return super().retrieve(request, *args, **kwargs)

    def _record_view(self, user, profile):
        ViewHistory.objects.update_or_create(viewer=user, viewed=profile, defaults={})

    @action(detail=True, methods=["get", "post"], url_path="photos")
    def photos(self, request, pk=None):
        profile = self.get_object()
        if request.method == "GET":
            return Response(ProfilePhotoWriteSerializer(profile.photos.all(), many=True).data)
        ser = ProfilePhotoWriteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        if request.FILES.get("image") is None and not request.data.get("image"):
            return Response({"image": "Файл обязателен."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            ser.save(profile=profile)
        except IntegrityError:
            return Response({"detail": "Главная фотография уже есть у профиля."}, status=status.HTTP_409_CONFLICT)
        return Response(ProfilePhotoWriteSerializer(ser.instance).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="liked")
    def liked(self, request, pk=None):
        to_ids = Like.objects.filter(from_user=request.user, value=True).values_list("to_user_id", flat=True)
        qs = Profile.objects.filter(user_id__in=to_ids).select_related("user").prefetch_related("photos")
        page = self.paginate_queryset(qs)
        data = ProfileListSerializer(page if page is not None else qs, many=True).data
        return self.get_paginated_response(data) if page is not None else Response(data)

    @action(detail=True, methods=["get"], url_path="disliked")
    def disliked(self, request, pk=None):
        to_ids = Like.objects.filter(from_user=request.user, value=False).values_list("to_user_id", flat=True)
        return Response(ProfileListSerializer(Profile.objects.filter(user_id__in=to_ids).select_related("user"), many=True).data)

    @action(detail=True, methods=["get"], url_path="views")
    def views(self, request, pk=None):
        qs = ViewHistory.objects.filter(viewer=request.user).select_related("viewed__user").order_by("-viewed_at")
        return Response(ViewHistorySerializer(qs, many=True).data)

    @action(detail=True, methods=["get"], url_path="received-likes")
    def received_likes(self, request, pk=None):
        qs = Like.objects.filter(to_user=request.user, value=True).select_related("from_user").order_by("-created_at")
        return Response([{"from_email": l.from_user.email, "created_at": l.created_at} for l in qs])

    @action(detail=True, methods=["get"], url_path="invitations")
    def invitations(self, request, pk=None):
        qs = Invitation.objects.filter(to_user=request.user).select_related("from_user").order_by("-created_at")
        return Response(InvitationSerializer(qs, many=True).data)


class LikeViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    serializer_class = LikeSerializer

    def get_queryset(self):
        qs = Like.objects.filter(from_user=self.request.user).select_related("to_user").order_by("-created_at")
        if (v := self.request.query_params.get("value")) in ("true", "false"):
            qs = qs.filter(value=(v == "true"))
        if (t := self.request.query_params.get("to_user")) and t.isdigit():
            qs = qs.filter(to_user_id=int(t))
        return qs

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            like, created = Like.objects.update_or_create(from_user=request.user, to_user=ser.validated_data["to_user"], defaults={"value": ser.validated_data["value"]})
        except IntegrityError:
            return Response({"detail": "Пара уже существует, обновите value."}, status=status.HTTP_409_CONFLICT)
        return Response(LikeSerializer(like).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def perform_destroy(self, instance):
        instance.delete()


class InvitationViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    serializer_class = InvitationSerializer

    def get_queryset(self):
        return Invitation.objects.filter(Q(from_user=self.request.user) | Q(to_user=self.request.user)).select_related("from_user", "to_user").order_by("-created_at")

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(from_user=request.user)
        return Response(ser.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        return Response({"detail": "Статус меняется через /accept/ и /decline/."}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        inv = self.get_object()
        if inv.to_user_id != request.user.id:
            return Response({"detail": "Принять может только получатель."}, status=status.HTTP_403_FORBIDDEN)
        inv.status = "accepted"; inv.save(update_fields=["status"])
        return Response(InvitationSerializer(inv).data)

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        inv = self.get_object()
        if inv.to_user_id != request.user.id:
            return Response({"detail": "Отклонить может только получатель."}, status=status.HTTP_403_FORBIDDEN)
        inv.status = "declined"; inv.save(update_fields=["status"])
        return Response(InvitationSerializer(inv).data)


class ProfilePhotoViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    queryset = ProfilePhoto.objects.select_related("profile__user").all()
    serializer_class = ProfilePhotoWriteSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MessageViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    serializer_class = MessageSerializer

    def get_queryset(self):
        me = self.request.user
        other_email = self.request.query_params.get("with")
        qs = Message.objects.filter(Q(from_user=me) | Q(to_user=me)).select_related("from_user", "to_user")
        if other_email:
            other = User.objects.filter(email=other_email).first()
            if other:
                qs = qs.filter(Q(from_user=other) | Q(to_user=other))
        return qs.order_by("sent_at")

    def create(self, request, *args, **kwargs):
        to_email = (request.data.get("to_user") or "").strip().lower()
        to_user = get_object_or_404(User, email=to_email)
        if to_user == request.user:
            return Response({"detail": "Нельзя писать самому себе."}, status=status.HTTP_400_BAD_REQUEST)
        if not (request.data.get("text") or "").strip():
            return Response({"detail": "text обязателен."}, status=status.HTTP_400_BAD_REQUEST)
        msg = Message.objects.create(from_user=request.user, to_user=to_user, text=request.data["text"])
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)