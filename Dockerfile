FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    groupadd -r app && useradd -r -g app -d /app app && \
    chown -R app:app /app
COPY entrypoint.sh .
RUN sed -i 's/\r$//' /app/entrypoint.sh && chmod +x /app/entrypoint.sh
COPY src/manage.py .
COPY src/dating dating
COPY src/core core
RUN python manage.py makemigrations core --noinput
RUN python manage.py collectstatic --noinput
RUN chown -R app:app /app
USER app
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]