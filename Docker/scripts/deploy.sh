#!/usr/bin/env bash
set -euo pipefail

SOURCE_PATH="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
DEPLOY_PATH="${DEPLOY_PATH:-/home/deploy/apps/wapi}"
export WAPI_IMAGE="${WAPI_IMAGE:?Set WAPI_IMAGE to the commit-tagged image}"
export MANAGER_IMAGE="${MANAGER_IMAGE:?Set MANAGER_IMAGE to the commit-tagged Manager image}"

if [[ ! -f "$DEPLOY_PATH/.env" ]]; then
  echo "Missing deployment .env at $DEPLOY_PATH/.env" >&2
  exit 1
fi

exec 9>"$DEPLOY_PATH/.deploy.lock"
flock 9

docker compose version
docker network inspect shared_mysql shared_redis >/dev/null

project="$(docker container inspect --format '{{ index .Config.Labels "com.docker.compose.project" }}' evolution_api 2>/dev/null || true)"
if [[ -n "$project" ]]; then
  export COMPOSE_PROJECT_NAME="$project"
fi

docker compose --project-directory "$DEPLOY_PATH" -f "$SOURCE_PATH/docker-compose.yaml" config --quiet
docker build --tag "$WAPI_IMAGE" "$SOURCE_PATH"
docker build --file "$SOURCE_PATH/Docker/manager.Dockerfile" --tag "$MANAGER_IMAGE" "$SOURCE_PATH"

install -m 644 "$SOURCE_PATH/docker-compose.yaml" "$DEPLOY_PATH/docker-compose.yaml.next"
mv -- "$DEPLOY_PATH/docker-compose.yaml.next" "$DEPLOY_PATH/docker-compose.yaml"

docker compose --project-directory "$DEPLOY_PATH" -f "$DEPLOY_PATH/docker-compose.yaml" \
  up -d --no-deps --no-build --pull never --wait --wait-timeout 300 api frontend
docker image tag "$WAPI_IMAGE" wapi-api:local
docker image tag "$MANAGER_IMAGE" wapi-manager:local
