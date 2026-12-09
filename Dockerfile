# App-image (E7 §1–2): Python 3.13-slim, niet-root, Gunicorn. Gebouwd op de server vanaf een Git-tag (P10).
FROM python:3.13.18-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

# Voor de back-up (P11, ADR 0031): pg_dump 17, age om te versleutelen, curl om te uploaden.
# Elke bouw haalt ook de beveiligingsupdates van Debian binnen (V15.2.1, #154): het basisimage loopt
# daar weken op achter.
RUN apt-get update     && apt-get upgrade -y --no-install-recommends     && apt-get install -y --no-install-recommends postgresql-client-17 age curl     && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt

COPY app/ /app/
# De leerinhoud, voor `manage.py importeer_inhoud` (FR-INH-01).
COPY skill/ /skill/
# De kennisdocumenten voor de gids, voor `manage.py importeer_kennis` (FR-KEN-03, P18).
COPY kennis/ /kennis/
# Statische bestanden komen in het image; WhiteNoise serveert ze. De waarden hier zijn alleen voor het bouwen.
RUN DJANGO_SECRET_KEY=alleen-voor-het-bouwen DJANGO_ALLOWED_HOSTS=bouw \
    DJANGO_CSRF_TRUSTED_ORIGINS=https://bouw DATABASE_URL=postgres://bouw@bouw/bouw \
    python manage.py collectstatic --noinput

RUN useradd --system --uid 10001 --no-create-home app
USER app

EXPOSE 8000
# Databasewijzigingen en de cachetabel bij elke start (P10), daarna Gunicorn: 2 werkprocessen × 8 threads (een trage gidsvraag houdt er één bezet).
# Geen toegangslog van Gunicorn: daarin staan volledige IP-adressen en links (NFR-PRV-02).
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py createcachetable && exec gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 2 --threads 8 --timeout 60 --no-control-socket"]
