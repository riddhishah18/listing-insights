# DigitalOcean Deploy Runbook

1. Create a 4 GB / 2 vCPU Ubuntu 24.04 droplet and add an SSH key.
2. Point `ygl.roombae.com` to the droplet IP with an A record.
3. SSH in and run `deploy/do-setup.sh`.
4. From `/opt/ygl`, run:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

5. Run initial setup:

```bash
docker compose exec web uv run python manage.py migrate
docker compose exec web uv run python manage.py createsuperuser
docker compose exec web uv run python manage.py sync_ygl
```

6. Open `https://ygl.roombae.com`. Caddy fetches the certificate on first request.

## Backups

Example daily host cron:

```cron
0 8 * * * docker compose -f /opt/ygl/docker-compose.yml exec -T db pg_dump -U ygl ygl | gzip > /opt/ygl/backups/ygl-$(date +\%F).sql.gz
```

Upload those files to DO Spaces or another encrypted backup target.

## Sizing

Expected steady-state memory is about 2.3 GB on a 4 GB droplet. Postgres data should remain under 200 MB for roughly five months. If the catalog grows beyond about 50k listings, move Postgres to DO Managed Postgres and downsize the app droplet.
