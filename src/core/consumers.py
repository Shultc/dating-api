import json
from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from .models import Message
User = get_user_model()
def _group_name(a, b):
    return f"chat_{min(a, b)}_{max(a, b)}"
class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        me = self.scope["user"]
        if me.is_anonymous:
            await self.close(); return
        their_email = self.scope["url_route"]["kwargs"]["their_email"]
        other = await sync_to_async(User.objects.filter(email=their_email).first)()
        if other is None or other == me:
            await self.close(); return
        self.other = other
        self.group = _group_name(me.id, other.id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
    async def disconnect(self, close_code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)
    async def receive(self, text_data=None):
        try:
            payload = json.loads(text_data or "{}")
        except json.JSONDecodeError:
            await self.send(json.dumps({"error": "JSON expected"}))
            return
        text = (payload.get("text") or "").strip()
        if not text:
            return
        msg = await sync_to_async(Message.objects.create)(from_user=self.scope["user"], to_user=self.other, text=text)
        await self.channel_layer.group_send(self.group, {"type": "chat.message", "id": msg.id, "from": self.scope["user"].email, "text": text, "sent_at": msg.sent_at.isoformat()})
    async def chat_message(self, event):
        await self.send(json.dumps({k: event[k] for k in ("id", "from", "text", "sent_at")}))