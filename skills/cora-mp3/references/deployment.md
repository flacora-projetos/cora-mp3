# Docker behind Caddy

Use `deploy/docker-compose.yml` for the server. The root `docker-compose.yml` publishes host port 8000. The deploy variant leaves the app port unpublished and places app and caddy on the cora network. Caddy reaches `app:8000` by service name. Binding the process to container loopback would break this connection.

1. Review `Dockerfile`. The Python builder installs requirements.txt, the Node builder runs npm ci and builds frontend/dist, and the Alpine runtime receives ffmpeg, ffprobe, Deno, the Python code and the SPA. Keep tini and entrypoint.sh. Regenerate requirements.txt with `make export` after dependency changes.
2. Copy `deploy/.env.example` to `deploy/.env` only if absent. Set CORA_APP_URL to the public HTTPS origin. Leave webhook values empty until a receiver is ready. Restrict access to .env, cookies, invitations and backups. Exclude them from version control and container build contexts.
3. Replace musica.exemplo.com in `deploy/Caddyfile` with the configured host. Point its DNS at the server. Allow inbound web traffic on 80 and 443 only through Caddy. Retain reverse_proxy app:8000 and persist caddy-data for certificate state.
4. Ensure the app can write `deploy/music` mounted at /downloads and `deploy/data` mounted at /data. Back up both before migrations. If using the optional cookie file, mount it privately and set DOWNTIFY_COOKIES_FILE to its container path.
5. From the repository root, when deployment is authorized, run:

```sh
docker compose -f deploy/docker-compose.yml config --quiet
docker compose -f deploy/docker-compose.yml up -d --build
docker compose -f deploy/docker-compose.yml ps
```

Verify HTTPS, sign-in, a direct /quiz reload, queue updates and seeking. Check that the app has no published host port. Recreate the app and verify library and account persistence. For rollback restore the previous image and matching data snapshot together. Avoid sharing rendered Compose configuration because it can include secrets.

## Prepare an isolated release

Use a clean build context. Inspect ignore rules before copying secrets anywhere.
Keep media, private configuration, databases and backups outside the build context
or explicitly exclude them. A selective COPY alone does not protect context uploads.
Use a private environment file readable only by the service operator.

```sh
umask 077
test -e deploy/.env || cp deploy/.env.example deploy/.env
mkdir -p deploy/music deploy/data
```

`deploy/.env.example:4`

```text
CORA_APP_URL=https://musica.exemplo.com

# Avisos de músicas novas por webhook (veja cora/AVISOS_WEBHOOK.md).
# Deixe vazio para desligar.
CORA_WEBHOOK_URL=
CORA_WEBHOOK_TOKEN=
# CORA_WEBHOOK_INTERVAL_HOURS=24
# CORA_WEBHOOK_CHECK_MINUTES=15

# Para onde a página de convite manda a pessoa (padrão: /quiz).
# CORA_CONVITE_PRIMEIRO_PASSO=/quiz
```

Set the public origin to the same host used by Caddy.
Leaving webhook credentials blank permits a local-only delivery test.
Keep the invitation target relative when moving between environments.

## Assemble the runtime

`Dockerfile:45`

```text
# Runtime configuration
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHON_COLORS=0 \
    DOWNTIFY_LOG_LEVEL=info \
    DOWNTIFY_HEALTHCHECK=1 \
    UID=1000 \
    GID=1000 \
    UMASK=022

WORKDIR /downtify
```

`Dockerfile:77`

```text
COPY --from=ffmpeg-bin /ffmpeg /usr/local/bin/ffmpeg
COPY --from=ffmpeg-bin /ffprobe /usr/local/bin/ffprobe

# Copy Python dependencies and their installed CLI entry points
COPY --from=builder /usr/local/lib/python3.15/site-packages /usr/local/lib/python3.15/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Application files
COPY --chmod=755 main.py entrypoint.sh healthcheck.sh ./
COPY downtify ./downtify

COPY --from=frontend-builder /frontend/dist ./frontend/dist
```

Verify architecture support for each binary stage on the target host.
A successful Python import cannot establish that ffmpeg or Deno will execute.
Retain the frontend build output alongside the backend in the final image.
Check the generated requirements against the locked Python dependencies.

`entrypoint.sh:1`

```sh
#!/bin/sh

LOG_LEVEL="${DOWNTIFY_LOG_LEVEL:-info}"
```

The shell executes Python directly and binds to all container interfaces. Installing su-exec and declaring UID, GID
and UMASK alone do not implement a privilege drop or apply a process mask.
Inspect effective IDs. For a non-root deployment set an explicit Compose user
after preparing writable paths and test all cache and migration writes.

## Restrict the network boundary

`deploy/docker-compose.yml:10`

```yaml
services:
  app:
    container_name: cora-mp3
    image: cora-mp3:latest
    build:
      context: ..
      dockerfile: Dockerfile
    restart: unless-stopped
    mem_limit: 2g
    cpus: 1.5
    env_file: .env
    volumes:
      - ./music:/downloads
      - ./data:/data
    environment:
      DOWNTIFY_PORT: '8000'
```

`deploy/docker-compose.yml:26`

```yaml
      # Opcional: cookies de uma conta secundária, se o YouTube pedir login.
      # DOWNTIFY_COOKIES_FILE: /data/youtube-cookies.txt
      TZ: America/Sao_Paulo
    networks: [cora]

  caddy:
    image: caddy:2
    restart: unless-stopped
    ports:
      - '80:80'
      - '443:443'
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy-data:/data
    depends_on: [app]
    networks: [cora]

networks:
  cora: {}
```

`deploy/Caddyfile:1`

```text
musica.exemplo.com {
	encode zstd gzip
	reverse_proxy app:8000
}
```

app is a Docker service name reachable on the shared network.
An app listener restricted to container loopback would be unreachable from Caddy.
The example network does not isolate the app from every other container on it.
Restrict membership and verify host publishing separately.
Use the root Compose example only after reviewing its public port mapping.

## Validate and restore

After startup inspect the health probe and a signed-in library listing separately.
GET /api/health has no body. A healthy response alone cannot certify the downloader.
Open /api/ws?client_id=fixture through the authenticated web client.
Inspect the protocol upgrade and a queue event before testing reconnect.
Verify a range read from a known fixture through the public origin.
Check that one invitation opens and that a revoked link fails.
Restart the service and confirm users, quiz answers and media survive.

For recovery stop writes and snapshot data and music at the same point.
Include certificate state separately and encrypt the private configuration backup.
Restore onto an isolated network with delivery disabled.
Compare a known track, its owners and the last processed notification cursor.
Only then switch traffic to the recovered installation.

## Reproduce and check from the repository root

```sh
docker compose -f deploy/docker-compose.yml config --quiet
docker compose -f deploy/docker-compose.yml ps
docker compose -f deploy/docker-compose.yml exec app id
docker compose -f deploy/docker-compose.yml exec app ffprobe -version
uv run pytest -q tests/test_health.py tests/test_health_db.py tests/db/test_migrations.py
```

- `tests/test_health.py` — `test_health_returns_ok_status`
- `tests/test_health_db.py` — `test_health_ok_when_database_reachable_or_sqlite`
- `tests/db/test_migrations.py` — `test_discover_sorts_by_version`
