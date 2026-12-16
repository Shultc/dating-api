from django.core.files.storage import default_storage
from django.db.models import F, Value
from django.db.models.functions import Greatest
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Like, Profile, ProfilePhoto

_prev_value = {}

@receiver(pre_save, sender=Like)
def _capture_like_prev_value(sender, instance, **kwargs):
    if instance.pk:
        _prev_value[instance.pk] = (
            Like.objects.filter(pk=instance.pk).values_list("value", flat=True).first()
        )

@receiver(post_save, sender=Like)
def bump_likes_count(sender, instance, created, **kwargs):
    if created and instance.value:
        Profile.objects.filter(user_id=instance.to_user_id).update(likes_count=F("likes_count") + 1)
    elif not created and instance.pk in _prev_value and _prev_value[instance.pk] and not instance.value:
        Profile.objects.filter(user_id=instance.to_user_id).update(likes_count=Greatest(F("likes_count") - 1, Value(0)))
    _prev_value.pop(instance.pk, None)

@receiver(post_delete, sender=Like)
def drop_likes_count(sender, instance, **kwargs):
    if instance.value:
        Profile.objects.filter(user_id=instance.to_user_id).update(likes_count=Greatest(F("likes_count") - 1, Value(0)))

@receiver(post_delete, sender=ProfilePhoto)
def delete_photo_file(sender, instance, **kwargs):
    name = getattr(instance.image, "name", "")
    if name:
        try:
            if default_storage.exists(name):
                default_storage.delete(name)
        except OSError:
            pass

@receiver(pre_save, sender=ProfilePhoto)
def cleanup_replaced_photo_file(sender, instance, **kwargs):
    if not instance.pk or not instance.image:
        return
    try:
        old = ProfilePhoto.objects.get(pk=instance.pk)
    except ProfilePhoto.DoesNotExist:
        return
    old_name = getattr(old.image, "name", "")
    new_name = getattr(instance.image, "name", "")
    if old_name and old_name != new_name and default_storage.exists(old_name):
        try:
            default_storage.delete(old_name)
        except OSError:
            pass