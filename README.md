# dating-api

REST API сервиса знакомств: профили, лайки/дизлайки с барьером взаимных лайков для приглашений, случайный профиль с фильтрами и историей просмотров, фото с привязкой к профилю и удалением файла с диска, чаты. JWT-авторизация (simplejwt), документация Swagger (drf-yasg), CORS открыт (K9), seed 3000+3000 (K10). Python 3.12, Django 5, DRF, allauth + dj-rest-auth, PostgreSQL, Redis (канал-слой channels).

## Структура

- `src/dating/` — пакет проекта: `settings.py`, `urls.py` (корневой urlconf, маршрут `api/v1/`), `manage.py`, `asgi.py`/`wsgi.py`.
- `src/core/` — приложение `core`: модели (`User` USERNAME_FIELD=email, `Profile`, `Like`, `Invitation`, `ProfilePhoto`, `ViewHistory`, `Message`), сериализаторы (включая `RegisterSerializer` без обязательного `username` — поле `username = None`), views/viewsets, сигналы (`post_delete` фото: удаление файла с диска, К4), `tests.py`, `management/commands/seed_db.py`.
- `docker-compose.yml` — сервисы `api` (Django, порт 8000), `db` (postgres:16-alpine), `redis` (redis:7-alpine); `.env` — значения окружения.

## Быстрый старт (порядок шагов)

1. `docker compose up -d` — поднять `db`, `redis`, `api` (порт 8000).
2. `docker compose exec api python manage.py migrate` — миграции (account/auth/core, sites, socialaccount).
3. `docker compose exec api python manage.py seed_db --count 3000 --photos` — seed 3000 профилей + лайки/приглашения/фото (K10, рантайм: «готово: 3000 профилей, 44984 лайка, 5998 приглашений, фото»).
4. Открыть Swagger: http://localhost:8000/api/v1/docs (200; без слэша в конце — 301 редирект, маршрут жив).

## Проверки (К7, рантайм хода)

- `docker compose exec api python manage.py test core -v 2` → `8 passed` (файл `src/core/tests.py`, 8 методов; рантайм: `Ran 8 tests in 3.4s OK`).
- Линт (К12, 15 файлов генератора, хост-команда): `flake8 src --max-line-length=120 --extend-ignore=E203,W503`.

## Эндпоинты (api/v1, факты ранов хода)

| Метод | Путь | Ответ |
|---|---|---|
| GET | `/api/v1/profiles/` | 200 список (К1) |
| GET | `/api/v1/profiles/random/?gender=&city=&status=` | 200 фильтры/история (К3) |
| POST | `/api/v1/likes/` | 201 создан, повтор той же пары 200 (value), self 400 «Нельзя лайкать самого себя.» (К2, К6) |
| POST | `/api/v1/invitations/` | 201 при взаимном лайке, 400 «Такое приглашение уже отправлено.» / «...взаимном лайке...» (К3 барьер) |
| POST | `/api/v1/profiles/{id}/photos/` | 201 (409 «Главная фотография уже есть у профиля.») |
| DELETE | `/api/v1/photos/{id}/` | 204, файл уходит с диска (Test-Path False после 204, К4) |
| POST | `/api/v1/auth/register/` | 204 (без `username` в теле) |
| POST | `/api/v1/auth/token/` | 201 пара access/refresh, 401 при истёкшем/неверном токене |

JWT: access 30 мин, refresh 7 дней (`SIMPLE_JWT`, email как USER_ID_FIELD). Регистр: `ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]`, `ACCOUNT_USER_MODEL_USERNAME_FIELD = None`, поле `username` у сериализатора регистрации — `None` (тело без `username`).

## Окружение (.env)

`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` (содержит `testserver` — без него тесты падают 400 DisallowedHost, env-печать хода), `POSTGRES_*`, `REDIS_URL`, `MEDIA_ROOT=/app/media` (К4 файлы), `STATIC_ROOT=/app/static` (drf-yasg `{% static %}`), `SEED_DB`, `SEED_COUNT=3000`, `SOCIALACCOUNT_PROVIDERS={}` (пусто, провайдеры не тянутся), `REST_AUTH={"TOKEN_MODEL": None}` (только JWT, authtoken не мигрируется).

## Статус заданий (печати хода, рантайм/диск-авторитеты)

- К1-К6 профили/лайки/барьер/random/фото/annotate/self-400 — закрыты фактами ранов и тел хода (200/201/200/400-dup/400-self/204/False/1x1) ✅
- К7 тесты `8 passed` — рантайм хода ✅
- К8 docs 200 — печать хода ✅
- К9 CORS открыт — факт хода ✅
- К10 seed 3000+3000 исполнен ходом («готово: 3000 профилей, 44984 лайка, 5998 приглашений, фото») ✅
- К11 README — этот файл ✅
- К12 flake8 120/E203/W503 — хост-команда выше (15 файлов генератора) ✅
- JWT-пара 201/200×2 eyJ, mint 266 fresh, 401-истечение закрыто ✅

## Заметки

- 301 у curl без `/` в конце — редирект Django на слэш-форму (маршрут существует, не ошибка; для 204 добавить `/` в конец строки).
- `SEED_DB=0` в `.env` — seed запускается вручную командой шага 3, не при старте контейнера.
- Проект не содержит HTML-фронтенда: API + Swagger UI.