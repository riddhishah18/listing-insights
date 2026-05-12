# DigitalOcean Deploy Runbook

1. Create a 1 GB / 1 vCPU Ubuntu 24.04 droplet ($6/mo basic plan) and add an SSH key.
2. SSH in as root and run `deploy/do-setup.sh` (installs Docker + UFW rules for 22/80).
3. Clone or copy this project into `/opt/insights`.
4. From `/opt/insights`, create `.env` from `.env.example`, fill in the placeholders, and set `DJANGO_ALLOWED_HOSTS` + `DJANGO_CSRF_TRUSTED_ORIGINS` to the droplet IP.
5. Deploy with one line:

```bash
bash deploy/one-line.sh
```

The web container waits for Postgres, runs migrations, collects static files, and starts Gunicorn. If `RUN_YGL_SYNC_ON_START=1`, it also runs `sync_ygl` once and writes a marker into the `deploy_state` Docker volume.

6. Create a superuser:

```bash
docker compose exec web uv run python manage.py createsuperuser
```

7. Open `http://<droplet-ip>/`. Caddy proxies port 80 → Gunicorn. No TLS — internal tool, IP-only access.

To manually run a YGL sync later:

```bash
docker compose exec web uv run python manage.py sync_ygl
```

## Backups

Example daily host cron:

```cron
0 8 * * * docker compose -f /opt/insights/docker-compose.yml exec -T db pg_dump -U insights insights | gzip > /opt/insights/backups/insights-$(date +\%F).sql.gz
```

Upload those files to DO Spaces or another encrypted backup target.

## Sizing

A 1 GB droplet is tight for the whole stack (Postgres + Redis + Django + Celery worker + beat). Watch memory with `docker stats`; if you see OOM kills or the app stalls, bump to the $12/mo 2 GB tier. Postgres data should stay under 200 MB for roughly five months. If the catalog grows beyond ~50k listings, move Postgres to DO Managed Postgres.
