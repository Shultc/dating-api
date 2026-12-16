import os
from datetime import date
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MIN_AGE, MAX_AGE = 18, 100

def validate_gender(value):
    if value not in {"male", "female", "other"}:
        raise ValidationError("РџРѕР»: РѕРґРЅРѕ РёР· male | female | other.")

def validate_status(value):
    if value not in {"search", "busy", "friends", "not_sure"}:
        raise ValidationError("РЎС‚Р°С‚СѓСЃ: search | busy | friends | not_sure.")

def validate_age(value):
    if not isinstance(value, date):
        raise ValidationError("Р”Р°С‚Р° СЂРѕР¶РґРµРЅРёСЏ РґРѕР»Р¶РЅР° Р±С‹С‚СЊ РґР°С‚РѕР№.")
    today = date.today()
    age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
    if not (MIN_AGE <= age <= MAX_AGE):
        raise ValidationError(f"Р’РѕР·СЂР°СЃС‚ РґРѕР»Р¶РµРЅ Р±С‹С‚СЊ РѕС‚ {MIN_AGE} РґРѕ {MAX_AGE} Р»РµС‚.")

def validate_city(value):
    if not str(value).strip() or len(str(value).strip()) < 2:
        raise ValidationError("Р“РѕСЂРѕРґ - РјРёРЅРёРјСѓРј 2 СЃРёРјРІРѕР»Р°.")

def validate_interests(value):
    if value is not None and len(str(value)) > 2000:
        raise ValidationError("РЈРІР»РµС‡РµРЅРёСЏ - РЅРµ РґР»РёРЅРЅРµРµ 2000 СЃРёРјРІРѕР»РѕРІ.")

def validate_image_file(value):
    if value is None:
        return
    name = getattr(value, "name", "")
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXT:
        raise ValidationError(f"Р¤РѕСЂРјР°С‚ РёР·РѕР±СЂР°Р¶РµРЅРёСЏ: {', '.join(ALLOWED_IMAGE_EXT)}.")
    if hasattr(value, "size") and value.size > MAX_IMAGE_BYTES:
        raise ValidationError("РР·РѕР±СЂР°Р¶РµРЅРёРµ С‚СЏР¶РµР»РµРµ 5 РњР‘.")