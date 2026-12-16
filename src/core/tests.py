import os, tempfile
from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Invitation, Like, Profile, ProfilePhoto, User

MEDIA_ROOT = tempfile.mkdtemp()


def _token(client, email="a@example.ru", password="C6vLk9Qa"):
    r = client.post("/api/v1/auth/token/", {"email": email, "password": password})
    return r.json()["access"]


def _register(client, email="a@example.ru", password="C6vLk9Qa", **extra):
    data = {"email": email, "password1": password, "password2": password}
    data.update(extra)
    return client.post("/api/v1/auth/register/", data)


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class LikeDislikeTests(APITestCase):
    def setUp(self):
        _register(self.client, "anna@example.ru")
        _register(self.client, "boris@example.ru")
        _register(self.client, "clara@example.ru")
        self.anna = User.objects.get(email="anna@example.ru")
        self.boris = User.objects.get(email="boris@example.ru")
        self.clara = User.objects.get(email="clara@example.ru")
        Profile.objects.update_or_create(user=self.anna, defaults={"full_name": "ТестА", "gender": "female", "birth_date": "2000-01-01", "city": "Казань", "status": "search"})
        Profile.objects.update_or_create(user=self.boris, defaults={"full_name": "ТестБ", "gender": "male", "birth_date": "1995-05-05", "city": "Казань", "status": "search"})
        Profile.objects.update_or_create(user=self.clara, defaults={"full_name": "ТестВ", "gender": "female", "birth_date": "1998-03-03", "city": "Казань", "status": "search"})
        self.assertIsNotNone(Profile.objects.filter(user=self.anna).first(), "setUp-проверка: профиль anna не создан update_or_create")
        self.assertIsNotNone(Profile.objects.filter(user=self.boris).first(), "setUp-проверка: профиль boris не создан update_or_create")
        self.assertIsNotNone(Profile.objects.filter(user=self.clara).first(), "setUp-проверка: профиль clara не создан update_or_create")
        self.token = _token(self.client, "anna@example.ru")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    def test_dislike_value_false(self):
        r = self.client.post("/api/v1/likes/", {"to_user": self.boris.id, "value": False})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertFalse(Like.objects.get(from_user=self.anna, to_user=self.boris).value)

    def test_duplicate_pair_updates_value(self):
        self.client.post("/api/v1/likes/", {"to_user": self.boris.id, "value": True})
        r = self.client.post("/api/v1/likes/", {"to_user": self.boris.id, "value": False})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(Like.objects.filter(from_user=self.anna, to_user=self.boris).count(), 1)
        self.assertFalse(Like.objects.get(from_user=self.anna, to_user=self.boris).value)

    def test_self_like_rejected(self):
        r = self.client.post("/api/v1/likes/", {"to_user": self.anna.id, "value": True})
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mutual_like_allows_invitation(self):
        self.client.post("/api/v1/likes/", {"to_user": self.boris.id, "value": True})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {_token(self.client, 'boris@example.ru')}")
        self.client.post("/api/v1/likes/", {"to_user": self.anna.id, "value": True})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        r = self.client.post("/api/v1/invitations/", {"to_user": self.boris.id, "kind": "date"})
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

    def test_invitation_without_mutual_like_rejected(self):
        self.client.post("/api/v1/likes/", {"to_user": self.boris.id, "value": True})
        r = self.client.post("/api/v1/invitations/", {"to_user": self.boris.id, "kind": "contact"})
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("взаимном", r.json()["non_field_errors"][0])

    def test_random_profile_respects_filters_and_history(self):
        Profile.objects.filter(user=self.boris).update(gender="female", city="Казань", status="search", birth_date=date(1995, 5, 5))
        r = self.client.get("/api/v1/profiles/random/", {"gender": "female", "city": "Казань", "status": "search"})
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.json()["city"], "Казань")
        r2 = self.client.get("/api/v1/profiles/random/", {"gender": "female", "city": "Казань", "status": "search"})
        self.assertNotIn(self.anna.profile.id, {r.json()["id"], r2.json()["id"]})

    def test_photo_delete_removes_file_from_disk(self):
        img = SimpleUploadedFile("cat.jpg", b"\xff\xd8\xff\xe0" + b"\x00" * 200, content_type="image/jpeg")
        r = self.client.post("/api/v1/profiles/{}/photos/".format(self.anna.profile.id), {"image": img, "is_main": True}, format="multipart")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        ph = ProfilePhoto.objects.filter(profile=self.anna.profile).first()
        path = ph.image.path
        self.assertTrue(path and os.path.exists(path))
        self.client.delete("/api/v1/photos/{}/".format(ph.id))
        self.assertFalse(os.path.exists(path))
        self.assertFalse(ProfilePhoto.objects.filter(pk=ph.id).exists())

    def test_unauthenticated_401(self):
        self.client.credentials()
        r = self.client.get("/api/v1/profiles/")
        self.assertEqual(r.status_code, status.HTTP_401_UNAUTHORIZED)