#!/bin/sh
set -e

# 1) ждём PostgreSQL без pg_isready (в slim-образе нет postgresql-client)
python - <<'PY'
import os, time
import psycopg
while True:
    try:
        psycopg.connect(
            dbname=os.environ.get("POSTGRES_DB", "dating"),
            user=os.environ.get("POSTGRES_USER", "dating"),
            password=os.environ.get("POSTGRES_PASSWORD"),
            host=os.environ.get("POSTGRES_HOST", "db"),
            port=int(os.environ.get("POSTGRES_PORT", 5432)),
        ).close()
        break
    except psycopg.OperationalError:
        time.sleep(1)
PY

# 2) миграции
python manage.py migrate --noinput

# 3) мок-данные, если запрошено (несколько тысяч записей)
if [ "${SEED_DB:-0}" = "1" ]; then
    python manage.py seed_db --count "${SEED_COUNT:-3000}" ${SEED_PHOTOS:+--photos}
fi

# 4) HTTP + WebSocket на одном порту (ASGI)
exec daphne -b 0.0.0.0 -p 8000 dating.asgi:application