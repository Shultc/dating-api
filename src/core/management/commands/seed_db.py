import random
from datetime import date, timedelta
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db.models import Count
from faker import Faker
from core.models import Invitation, Like, Profile, ProfilePhoto, User, ViewHistory

fake = Faker("ru_RU")
GENDERS = ["male", "female", "other"]
STATUSES = ["search", "busy", "friends", "not_sure"]
PNG_1X1 = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00" b"\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")

class Command(BaseCommand):
    help = "Наполняет БД моковыми пользователями (--count 3000 --photos)."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=3000)
        parser.add_argument("--photos", action="store_true", help="создать по 1-3 фото 1x1 PNG на профиль")

    def handle(self, *args, **options):
        count = max(10, options["count"])
        self.stdout.write(f"создаю {count} пользователей...")
        users, profiles = [], []
        for i in range(count):
            email = f"user{i+1}_{fake.first_name()}{i}@example.ru"
            u = User(email=email)
            u.set_password("C6vLk9Qa")
            users.append(u)
        User.objects.bulk_create(users, batch_size=500)
        today = date.today()
        for i, u in enumerate(users):
            b = today - timedelta(days=random.randint(18 * 365, 60 * 365))
            profiles.append(Profile(user=u, full_name=fake.name(), gender=random.choice(GENDERS), birth_date=b, city=fake.city(), interests=fake.sentence(nb_words=6), status=random.choice(STATUSES)))
        Profile.objects.bulk_create(profiles, batch_size=500)
        self.stdout.write("лайки/дизлайки...")
        likes, seen = [], set()
        for u in users:
            for t in random.sample(users, min(15, len(users) - 1)):
                if t.id == u.id or (u.id, t.id) in seen:
                    continue
                seen.add((u.id, t.id))
                likes.append(Like(from_user=u, to_user=t, value=random.random() > 0.3))
        Like.objects.bulk_create(likes, batch_size=1000)
        self.stdout.write("просмотры...")
        prof_by_user = {p.user_id: p for p in Profile.objects.all()}
        for u in users:
            for t in random.sample(users, min(3, len(users))):
                if t.id != u.id and t.id in prof_by_user:
                    ViewHistory.objects.update_or_create(viewer=u, viewed=prof_by_user[t.id], defaults={})
        self.stdout.write("приглашения...")
        inv, liked_me = [], {}
        for lk in likes:
            if lk.value:
                liked_me.setdefault(lk.to_user_id, set()).add(lk.from_user_id)
        for u in users:
            pool = list(liked_me.get(u.id, []))
            k = min(2, len(pool))
            if k == 0:
                continue
            for t_id in random.sample(pool, k):
                inv.append(Invitation(from_user=u, to_user_id=t_id, kind=random.choice(["date", "contact"])))
        Invitation.objects.bulk_create(inv, batch_size=500)
        if options["photos"]:
            self.stdout.write("фото 1x1 PNG (--photos)...")
            existing_main = set(ProfilePhoto.objects.filter(is_main=True).values_list("profile_id", flat=True))
            photos = []
            for p in profiles:
                n = random.randint(1, 3)
                for k in range(n):
                    f = ContentFile(PNG_1X1, name=f"seed/{p.user_id}_{k}.png")
                    ph = ProfilePhoto(profile=p, is_main=(k == 0 and p.id not in existing_main))
                    ph.image.save(f.name, f, save=False)
                    photos.append(ph)
            ProfilePhoto.objects.bulk_create(photos, batch_size=500)
        self.stdout.write("пересчёт likes_count...")
        counts = dict(Like.objects.filter(value=True).values_list("to_user_id").annotate(c=Count("id")))
        batch = []
        for p in Profile.objects.all():
            p.likes_count = counts.get(p.user_id, 0)
            batch.append(p)
        Profile.objects.bulk_update(batch, ["likes_count"], batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"готово: {count} профилей, {len(likes)} лайков, {len(inv)} приглашений" + (", фото" if options["photos"] else "")))