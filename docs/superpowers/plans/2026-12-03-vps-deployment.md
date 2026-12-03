# VPS Deployment Implementation Plan

**Goal:** Deploy validated `main` commits to `/home/deploy/apps/wapi` with the `msi-production` runner in group `Default`.

**Architecture:** GitHub-hosted CI checks shell deployment behavior, lint, and the MySQL build. A dependent job builds a commit-tagged image on the VPS, installs the Compose file, and waits for API health. Production credentials remain in the VPS `.env`.

**Tech Stack:** GitHub Actions, Bash, Docker Compose, Node.js 24, MySQL, Redis.

**Spec:** The user's approved Docker Compose deployment, shared Redis/MySQL from `../central-infra`, and removal of local Redis/PostgreSQL services.

## Global Constraints

- Deploy only pushes to `main`, after CI succeeds, using runner group `Default` and label `msi-production`.
- Preserve the existing Compose project name, instance volume, frontend, and API port binding.
- Publish the API on VPS loopback port `8001` and the frontend on port `3001`; keep the API's container port `8080`.
- Use external `shared_mysql` and `shared_redis`; Redis account/prefix is `msi_evolution`.
- Do not stop the running API before its replacement image builds successfully.
- Do not delete volumes, clean the deployment directory, or put credentials in Git/logs.

## Review Focus

- Missing deployment `.env`: fail before building or changing the installed Compose file.
- Missing shared network: fail before building or replacing the API.
- Failed build: preserve the installed Compose file and running API.
- Failed health wait: return failure; database migrations prohibit unconditional rollback.
- PR/develop events: CI runs on GitHub-hosted machines; deployment is skipped.

## Tasks

- [x] Add an isolated deployment test using a fake Docker command; verify failure before implementing the script.
- [x] Update Compose, Redis example settings, and deployment script; verify guard failures, build failure, health failure, and successful image/config deployment.
- [x] Add the dependent deployment job and remove the upstream `main` image-publishing workflow.
- [x] Document VPS prerequisites, credentials, retained resources, deployment and recovery limits.
- [x] Resolve the observed MySQL build failures with connector-aware JSON paths and the missing MySQL label constraint/cache field; test both connectors and isolated MySQL migrations.
- [x] Run deployment tests, Compose config assertions, shell/workflow checks, and the Docker build where available. Record actual results and limitations.

## Verification and review

- Six deployment tests pass, including concurrent invocations; the concurrency test failed before adding the host lock.
- MySQL 8.4: all 19 migrations apply from an empty database; a second run has no pending migrations. Tenant-scoped JSON filters, label upserts and cache writes pass.
- Duplicate-label fixture: the new migration fails before changing columns, then succeeds after deliberate duplicate cleanup.
- Lint, JSON-path tests, and TypeScript/build checks pass for the MySQL and PostgreSQL clients.
- The new `/health` endpoint and the exact Compose probe pass against a running isolated API with external network access disabled.
- Independent review found queue cancellation, an external dependency in the old health probe, and partial migration failure. These are fixed with a host-local lock, a local health route, and DDL ordering/recovery documentation.
- Existing PostgreSQL-only raw queries and Redis `SCAN` ACL limits remain documented in `docs/deployment.md`; this task does not port every integration or change central infrastructure permissions.
- Clean production-image verification is incomplete: the first build failed at `npm ci --silent` with exit code 146; the diagnostic retry with normal npm output was stopped after stalling at dependency installation. A separate `npm ci` using the matching-lockfile development image succeeded. Production Dockerfile output now retains installation errors for diagnosis.
- No VPS access, production deployment, data deletion, commit, or push was performed.
