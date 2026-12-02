FROM python:3.13-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Liberation fonts are metric-compatible with Arial/Times (what the browser preview uses),
# so PDF line breaks match the preview; DejaVu adds broad Unicode coverage.
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN useradd --create-home --uid 10001 infyro \
    && mkdir -p /data/private_media /app/staticfiles \
    && chown -R infyro /data /app
USER infyro

ENV PRIVATE_MEDIA_ROOT=/data/private_media     HF_HOME=/app/hf_cache     WHISPER_MODEL=base.en
# Bake the Whisper weights into the image so the first spoken answer doesn't wait on a download.
# (If the build has no network this is skipped and the model is fetched on first use instead.)
RUN python -c "import os; from faster_whisper import download_model; download_model(os.environ['WHISPER_MODEL'])"     || echo "Whisper model not pre-downloaded"
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn infyro.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS:-3} --timeout 120 --access-logfile -"]
