# Deploy WAPI on the VPS

Pushes to `main` run deployment-script tests, lint, MySQL migrations/compatibility tests against a temporary MySQL service, and build both API and Manager images on a GitHub-hosted runner. After those checks pass, the job targets runner group `Default` with label `msi-production` to build and deploy both applications on the VPS. PRs and `develop` pushes only run CI.

The deployment job checks that its validated commit is still the head of `main`. The single VPS runner processes jobs sequentially, and a host-local `flock` also serializes the deployment script. GitHub concurrency groups are deliberately avoided because they can discard a newer pending deployment when an older CI run completes later. A newer push does not interrupt an active deployment. The previous upstream Docker Hub publisher for `main` has been removed. The existing tag and `develop` publishing workflows are separate from VPS deployment.

For a manual deployment from a repository checkout, run `DEPLOY_PATH=/home/deploy/apps/wapi bash Docker/scripts/deploy.sh`. It builds both images locally by default and uses the existing production `.env`, networks, and volumes.

## VPS prerequisites

- Keep the runner online as a service on the VPS. Assign the `msi-production` label only to the intended deployment runner, and allow the `Default` runner group to access this repository. Its user needs Docker access and write access to `/home/deploy/apps/wapi`.
- Install Git, Bash, `flock` (Debian's `util-linux`), and Docker with Compose v2 supporting `up --wait` and `--wait-timeout`.
- Start shared MySQL and Redis from `/home/deploy/apps/central-infra` before deploying WAPI. The existing `shared_mysql` and `shared_redis` networks must be present.
- Keep the production environment at `/home/deploy/apps/wapi/.env`, readable only by the deployment account. Do not put it in Git, GitHub artifacts, or workflow logs.
- Restrict production runner access to trusted repository workflows. The PR job uses GitHub-hosted runners.

No SSH or Docker registry credentials are needed for this deployment: the runner builds images locally on the VPS.

## Shared service configuration

Update these settings in the VPS `.env`, preserving the other application settings:

```dotenv
DATABASE_PROVIDER=mysql
DATABASE_CONNECTION_URI='mysql://wapi_evolution:<encoded-password>@mysql-main:3306/wapi_evolution'
CACHE_REDIS_ENABLED=true
CACHE_REDIS_URI='redis://msi_evolution:<encoded-password>@redis-main:6379/0'
CACHE_REDIS_PREFIX_KEY=msi_evolution
CACHE_REDIS_SAVE_INSTANCES=false
DATABASE_SAVE_DATA_INSTANCE=true
```

Use the MySQL application password from `central-infra/secrets/prod/mysql/wapi_evolution` and the Redis application password from `central-infra/secrets/prod/redis/msi_evolution`. Replace the placeholders privately on the VPS; URL-encode passwords when needed. Do not use infrastructure admin credentials. Compose fixes the database provider to MySQL and the Redis prefix to `msi_evolution`, matching the shared account's key permissions.

The current `central-infra` Redis ACL does not permit `SCAN`, which WAPI uses for cache listing/clearing. Normal prefixed reads/writes use allowed commands. Keep Redis instance storage disabled and verify affected cache operations before production adoption; do not grant Redis admin credentials to bypass the ACL. Adjusting that shared ACL or changing WAPI's cache listing implementation is separate work.

If the old installation uses Redis instance storage, migrate its WhatsApp session/authentication data or plan to re-pair sessions before changing the storage settings or retiring its Redis container. Keeping the instance volume alone does not move Redis-backed sessions into MySQL.

## Deployment behavior

`Docker/scripts/deploy.sh` validates the VPS `.env`, required networks, and Compose configuration before building. It builds `wapi-api:<commit-sha>` from the runner's checked-out source. A build failure leaves the running container and installed Compose file intact.

After building, the script atomically replaces `/home/deploy/apps/wapi/docker-compose.yaml` and recreates only `api`. It waits up to 300 seconds for the local `/health` HTTP check, which makes no external requests. The container entrypoint runs the existing database migrations and Prisma generation before starting the API. After success, the image also receives the `wapi-api:local` tag for subsequent Compose commands.

`GET /health` is unauthenticated and returns HTTP 200 with `{"status":"ok"}` once the HTTP server is running. It exposes no configuration or credentials.

The project name is read from the existing `evolution_api` container to retain its Compose volume identity. If no API container exists, Compose uses the deployment directory name (`wapi`) or `COMPOSE_PROJECT_NAME` from the VPS `.env`. If the original installation used a custom project name, retain it in `.env` for manual operations too.

The API is published on host port `8001` to container port `8080`; Evolution Manager is published on host port `3001` to container port `3000`. Both bind on all host interfaces. The Manager image builds the checked-out `evolution-manager-v2` source with Node.js Alpine and serves `dist` using `serve` in single-page mode. Source code in the VPS app directory is not synchronized; both images are built from the runner checkout. Open the Manager at `http://<server-ip>:3001` and enter `http://<server-ip>:8001` as its Evolution API URL. The API CORS configuration allows browser origins; `CORS_ORIGIN=*` is reflected per request by the API's CORS callback.

The production Compose file no longer defines Redis or PostgreSQL containers or their volumes. Old containers are not automatically removed. Once shared-service connectivity and data have been verified, retire only the old WAPI-owned containers:

```bash
docker stop evolution_redis evolution_postgres
docker rm evolution_redis evolution_postgres
```

Run those commands only if these are the retired containers from the previous WAPI stack. Existing Redis/PostgreSQL volumes are retained; the pipeline never runs `down`, volume deletion, or global pruning.

## First deployment and failures

Before pushing, verify that the MySQL database/account and Redis account have been provisioned and that an appropriate MySQL backup exists. Moving from PostgreSQL to MySQL does not migrate existing application data. Deploying the new image briefly interrupts the single API container and its active WhatsApp connections.

This change adds the missing nullable `IsOnWhatsapp.lid` column and per-instance unique label index to MySQL. Check for duplicate labels before deploying:

```sql
SELECT labelId, instanceId, COUNT(*) AS copies
FROM Label
WHERE labelId IS NOT NULL
GROUP BY labelId, instanceId
HAVING COUNT(*) > 1;
```

Existing duplicates cause the unique-index migration to fail before adding the cache column. Resolve duplicates deliberately; the migration does not discard data automatically. If Prisma has already recorded a failed migration, resolve its state after correcting the data, then rerun the latest deployment:

```bash
WAPI_IMAGE=wapi-api:<commit-sha> docker compose run --rm --no-deps --entrypoint npx api \
  prisma migrate resolve --rolled-back 20261203000000_align_whatsapp_cache_and_labels \
  --schema prisma/mysql-schema.prisma
```

JSON filters now use the path syntax for the selected database connector, preserving PostgreSQL support.

The existing application also has PostgreSQL-only raw queries in chat listing, read/unread handling, label updates, and some Chatwoot synchronization paths. Those operations still need a MySQL port and endpoint tests; this deployment change does not establish full MySQL feature compatibility. CI verifies the connector-aware Prisma filters, label upserts, cache fields, migrations, and build.

Push the changes to `main`, then follow **Actions → CI and Deploy**. A health timeout fails the deployment job; it does not automatically roll back database migrations or the container. Inspect the API on the VPS:

```bash
cd /home/deploy/apps/wapi
docker compose -f docker-compose.yaml ps api
docker compose -f docker-compose.yaml logs --tail 100 api
```

Review logs locally before sharing because application logs may contain sensitive data. Recover using a previously built `wapi-api:<commit-sha>` image only after confirming schema compatibility. Supply `WAPI_IMAGE` when selecting an older image; restore database backups only through the infrastructure recovery procedure.

## Local checks

```bash
python3 Docker/scripts/test_deploy.py
bash -n Docker/scripts/deploy.sh
docker compose --env-file .env.example -f docker-compose.yaml config --quiet
```

Compose validation does not verify network existence, credentials, or live service connectivity. The HTTP health check verifies API responsiveness; it does not verify every Redis cache operation or WhatsApp session.
