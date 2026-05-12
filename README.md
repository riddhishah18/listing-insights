# Insights

Standalone Django project for syncing YouGotListings rental data and viewing listing market analytics.

## Local Dev Setup

```bash
cd listing-insights
cp .env.example .env
docker compose up --build
```

Set `YGL_API_KEY` in `.env` before running a real sync. Keep `.env` local and private.

## Migrations

```bash
docker compose exec web uv run python manage.py migrate
```

## Create Superuser

```bash
docker compose exec web uv run python manage.py createsuperuser
```

## Manual Sync

```bash
docker compose exec web uv run python manage.py sync_ygl
```

The sync runs five source-filtered passes, stores JSON response fields, logs status/price/fee/source changes, and marks previously active missing listings as `INFERRED_OFFMARKET`.

## Tests

```bash
./scripts/test.sh
```

Or directly:

```bash
uv run pytest
```

## Deploying To DigitalOcean

See [deploy/README.md](deploy/README.md).

Once Docker is installed and `.env` is populated on the server, deploy with one line:

```bash
bash deploy/one-line.sh
```

## Environment Variables

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `YGL_API_KEY`, `YGL_API_URL`, `YGL_ADVANCED_ACCESS`, `YGL_REQUEST_DELAY_MS`, `YGL_PAGE_SIZE`, `YGL_CITY_NEIGHBORHOOD`, `SYNC_HOURS_UTC`, `RUN_YGL_SYNC_ON_START`, `DEPLOY_STATE_DIR`, `DATABASE_WAIT_ATTEMPTS`, `DATABASE_WAIT_SECONDS`, `TIME_ZONE`, `SHOW_AGENT_CONTACT_INFO`, `SENTRY_DSN`.

Set `RUN_YGL_SYNC_ON_START=1` only when you want the web container to run `sync_ygl` once during deploy. Production stores the completion marker in the `deploy_state` Docker volume, so restarts skip it after the first successful run.

`SHOW_AGENT_CONTACT_INFO=0` hides MLS phone columns while still storing the fields. Review YGL terms before enabling it.

## Troubleshooting

Rate-limit errors: increase `YGL_REQUEST_DELAY_MS` above `600`.

Sync failures: check the latest `SyncRun.error_message` in Django admin, then retry with `python manage.py sync_ygl`.

Celery beat not firing: confirm the `beat` container is running and that `SYNC_HOURS_UTC` contains comma-separated UTC hours like `10,22`.

Empty dashboard: run migrations, create a superuser, run a manual sync, then refresh `/overview/`.
