from django.urls import include, path
from rest_framework.routers import DefaultRouter
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

from core.views import (
    InvitationViewSet, LikeViewSet, MessageViewSet,
    ProfilePhotoViewSet, ProfileViewSet,
)
from dj_rest_auth.registration.views import RegisterView
from core.serializers import RegisterSerializer
class AppRegisterView(RegisterView):
    serializer_class = RegisterSerializer

router = DefaultRouter()
router.register(r"profiles", ProfileViewSet, basename="profile")
router.register(r"likes", LikeViewSet, basename="like")
router.register(r"invitations", InvitationViewSet, basename="invitation")
router.register(r"photos", ProfilePhotoViewSet, basename="photo")
router.register(r"messages", MessageViewSet, basename="message")

schema_view = get_schema_view(
    openapi.Info(title="dating-api", default_version="v1", description="Документация API dating-api"),
    public=True,
    patterns=[path("api/v1/", include(router.urls))],
)

urlpatterns = [
    path("api/v1/docs/", schema_view.with_ui("swagger", cache_timeout=0)),
    path("api/v1/", include(router.urls)),
    path("api/v1/auth/", include("allauth.urls")),
    path("api/v1/auth/register/", AppRegisterView.as_view(), name="register"),
    path("api/v1/auth/", include("dj_rest_auth.registration.urls")),
    path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view(), name="token_obtain_pair_refresh"),
    path("api/v1/auth/token/verify/", TokenVerifyView.as_view(), name="token_obtain_pair_verify"),
]