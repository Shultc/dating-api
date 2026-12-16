from django.urls import path
from .consumers import ChatConsumer
websocket_urlpatterns = [path("ws/chat/<str:their_email>/", ChatConsumer.as_asgi())]