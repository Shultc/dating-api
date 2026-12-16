from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

GENDER_CHOICES = (("male", "РјСѓР¶СЃРєРѕР№"), ("female", "Р¶РµРЅСЃРєРёР№"), ("other", "РґСЂСѓРіРѕРµ"))
STATUS_CHOICES = (("search", "РІ РїРѕРёСЃРєРµ"), ("busy", "Р·Р°РЅСЏС‚(Р°)"), ("friends", "РѕР±С‰РµРЅРёРµ/РґСЂСѓР·СЊСЏ"), ("not_sure", "РЅРµ РѕРїСЂРµРґРµР»РёР»СЃСЏ(Р°СЃСЊ)"))
KIND_CHOICES = (("date", "РїСЂРёРіР»Р°С€РµРЅРёРµ РЅР° СЃРІРёРґР°РЅРёРµ"), ("contact", "РѕР±РјРµРЅ РєРѕРЅС‚Р°РєС‚Р°РјРё"))
INV_STATUS_CHOICES = (("pending", "РѕР¶РёРґР°РµС‚"), ("accepted", "РїСЂРёРЅСЏС‚Рѕ"), ("declined", "РѕС‚РєР»РѕРЅРµРЅРѕ"))

class User(AbstractUser):
    email = models.EmailField(unique=True, db_index=True)
    username = models.CharField(max_length=150, blank=True, default="", db_index=True)
    avatar = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    class Meta:
        verbose_name = "РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ"
        verbose_name_plural = "РїРѕР»СЊР·РѕРІР°С‚РµР»Рё"
        indexes = [models.Index(fields=["email"]), models.Index(fields=["-created_at"])]
    def save(self, *args, **kwargs):
        if not self.username:
            import uuid
            self.username = uuid.uuid4().hex[:16]
        super().save(*args, **kwargs)
    def __str__(self):
        return self.email

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField(max_length=150, db_index=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    birth_date = models.DateField(db_index=True)
    city = models.CharField(max_length=100, db_index=True)
    interests = models.TextField(default="", blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="search", db_index=True)
    privacy = models.JSONField(default=dict, blank=True)
    likes_count = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "РїСЂРѕС„РёР»СЊ"
        verbose_name_plural = "РїСЂРѕС„РёР»Рё"
        indexes = [models.Index(fields=["gender", "status", "city"]), models.Index(fields=["birth_date"]), models.Index(fields=["-likes_count"])]
    @property
    def age(self):
        today = timezone.now().date()
        b = self.birth_date
        return today.year - b.year - ((today.month, today.day) < (b.month, b.day))
    def __str__(self):
        return f"{self.full_name}, {self.city}"

class ProfilePhoto(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="photos/%Y/%m/%d/", blank=True, default="")
    is_main = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        verbose_name = "С„РѕС‚Рѕ РїСЂРѕС„РёР»СЏ"
        verbose_name_plural = "С„РѕС‚РѕРіСЂР°С„РёРё РїСЂРѕС„РёР»СЏ"
        constraints = [models.UniqueConstraint(fields=["profile"], condition=models.Q(is_main=True), name="uniq_main_photo")]
        indexes = [models.Index(fields=["profile", "is_main"])]

class Like(models.Model):
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_likes")
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_likes")
    value = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        verbose_name = "Р»Р°Р№Рє/РґРёР·Р»Р°Р№Рє"
        verbose_name_plural = "Р»Р°Р№РєРё Рё РґРёР·Р»Р°Р№РєРё"
        constraints = [models.UniqueConstraint(fields=["from_user", "to_user"], name="uniq_like_pair")]
        indexes = [models.Index(fields=["to_user", "value"]), models.Index(fields=["from_user", "-created_at"])]

class ViewHistory(models.Model):
    viewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="views_sent")
    viewed = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="views_received")
    viewed_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "РїСЂРѕСЃРјРѕС‚СЂ РїСЂРѕС„РёР»СЏ"
        verbose_name_plural = "РёСЃС‚РѕСЂРёСЏ РїСЂРѕСЃРјРѕС‚СЂРѕРІ"
        constraints = [models.UniqueConstraint(fields=["viewer", "viewed"], name="uniq_view_pair")]
        indexes = [models.Index(fields=["viewer", "-viewed_at"]), models.Index(fields=["viewed", "-viewed_at"])]

class Invitation(models.Model):
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="invitations_sent")
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="invitations_received")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    status = models.CharField(max_length=10, choices=INV_STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        verbose_name = "РїСЂРёРіР»Р°С€РµРЅРёРµ"
        verbose_name_plural = "РїСЂРёРіР»Р°С€РµРЅРёСЏ"
        constraints = [models.UniqueConstraint(fields=["from_user", "to_user", "kind"], name="uniq_invitation")]
        indexes = [models.Index(fields=["to_user", "status"]), models.Index(fields=["from_user", "-created_at"])]

class Message(models.Model):
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_sent")
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_received")
    text = models.TextField()
    is_read = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        verbose_name = "СЃРѕРѕР±С‰РµРЅРёРµ"
        verbose_name_plural = "СЃРѕРѕР±С‰РµРЅРёСЏ"
        indexes = [models.Index(fields=["from_user", "to_user", "-sent_at"]), models.Index(fields=["to_user", "is_read"])]