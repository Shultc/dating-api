from django.contrib import admin
from .models import Invitation, Like, Message, Profile, ProfilePhoto, User, ViewHistory
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "username", "is_staff", "created_at")
    search_fields = ("email", "username")
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "gender", "city", "status", "likes_count")
    list_filter = ("gender", "status", "city")
    search_fields = ("full_name", "city")
@admin.register(ProfilePhoto)
class ProfilePhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "profile", "is_main", "created_at")
@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "value", "created_at")
@admin.register(ViewHistory)
class ViewHistoryAdmin(admin.ModelAdmin):
    list_display = ("viewer", "viewed", "viewed_at")
@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "kind", "status", "created_at")
@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "text", "is_read", "sent_at")