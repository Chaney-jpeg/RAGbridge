# Operations and deployment

## Runtime layout

`render.yaml` defines two free web services (FastAPI and Next.js) and a free
PostgreSQL database with pgvector. To honor the no-cost constraint, the
asynchronous ingestion loop runs as a supervised background task inside the
free API web service when `RUN_INGESTION_WORKER_IN_API=true`; no Render
background-worker resource is created. The local development command can
still run the worker as a separate process.

This co-hosting is a demo trade-off: Render's free web service can sleep when
idle, so ingestion pauses during sleep and resumes when the API wakes. Queued
job state is in PostgreSQL and the worker's lease/retry handling makes
interrupted work recoverable, but the free service does not provide
always-on/background-processing guarantees. PostgreSQL is the relational
source of truth and stores pgvector embeddings. API file objects use the
selected S3-compatible bucket; the local filesystem adapter is development
only and refuses `ENVIRONMENT=production`.

The Blueprint is configuration only. It has not been applied to a Render
account, and it does not prove an account, secrets, storage bucket, or
deployment are ready. Create a Blueprint from the pushed
`chaney-jpeg-milestone-0-foundation` branch, inspect the proposed resources,
and apply only if the Dashboard shows two `free` web services and a `free`
Postgres database. Do not apply if Render proposes a paid resource. Fill the
service-level `sync: false` variables in the Dashboard; secrets are
intentionally not stored in the shared environment group. Required values
include:

- `JWT_ISSUER` and base64-encoded `JWT_PUBLIC_KEY_B64` from the trusted host.
- `GOOGLE_API_KEY` for Gemini embedding and answer providers.
- `DOCUMENT_STORAGE_BUCKET`, `DOCUMENT_STORAGE_REGION`,
  `DOCUMENT_STORAGE_ENDPOINT_URL` for non-AWS S3-compatible providers, and
  restricted `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` credentials for
  the existing S3-compatible bucket.
- `NEXT_PUBLIC_API_URL` is wired from the API service's Render hostname. Set
  API `CORS_ORIGINS` to the frontend's HTTPS Render origin shown in the
  Dashboard (for example, `https://<frontend-host>.onrender.com`).
- `DATABASE_URL` is supplied by the Blueprint database connection.

After first deployment, verify `/health` and `/ready`, the API `/docs`, the
frontend, an authorized upload/status/query/citation flow, and cross-course
and cross-application denial. The API startup command applies migrations.
Render's free Postgres is limited to one per workspace and expires after 30
days; free web services can sleep and consume the workspace's free instance
hours. This Blueprint creates no paid Render resource, but it is not a
long-lived production deployment.

Use a dedicated bucket and credentials per environment. Grant only the
required object read/write/delete permissions for the configured bucket and
prefix. Keep server-side encryption enabled, deny public object access, turn
on versioning where supported, and configure lifecycle/retention to match the
institution's policy. Never place provider keys, private JWT signing keys, or
bucket credentials in Git, browser code, or logs.

The Blueprint intentionally uses only free Render resources. A dedicated
Render background worker has no free compute plan, so ingestion is hosted in
the API process instead of silently adding a paid resource. Render's free
Postgres expires after 30 days and has no managed backup/PITR guarantees;
verify the current free-tier limits before applying. Do not add paid plans
unless the project owner explicitly changes the no-bill requirement.

## Migrations and startup

The API start command applies Alembic migrations before serving HTTP. Review
the migration SQL and take a database backup before production schema changes.
Migrations are forward-only operational actions in a deployment; do not use
an automatic downgrade as a production recovery procedure.

Check:

- `/health` for process liveness and `/ready` for database connectivity.
- Render API (including its embedded worker) and frontend deployment logs
  for sanitized failure codes and startup failures.
- `/api/v1/admin/documents`, `/api/v1/admin/queries`, and
  `/api/v1/admin/audit-events` for bounded, application-scoped operational
  summaries. These endpoints require an explicit database administrator
  grant. They do not return raw questions or document text.
- Worker queue state and document failure codes; retry/re-upload after
  resolving the provider or source-file issue.

Query logs retain collection/chunk identifiers, model/outcome/latency, and an
optional HMAC of the question when `QUERY_HASH_SECRET` is set. Raw query
text, authorization tokens, and extracted document content are not written
to telemetry. Establish a retention/cleanup policy for these records before
production use.

## Backup and recovery

Back up PostgreSQL and object storage as a coordinated application dataset.
Database-only restore is insufficient if document objects are missing, and
object-only restore is insufficient if corresponding document, membership,
chunk, and embedding rows are missing.

Before launch, configure provider-native automated PostgreSQL backups/PITR
and object-store versioning/replication according to the chosen recovery
point and recovery-time objectives. Document who can restore them, test a
restore in a separate environment, and verify that document storage keys,
database rows, chunks, and embeddings agree. No backup schedule, retention
period, or restore drill is configured or verified by this repository.

## Production readiness boundaries

- Configure edge/API rate limiting for upload and query routes before
  exposing the API publicly; the MVP does not include a shared distributed
  rate limiter.
- Malware scanning is not integrated. Scan uploads at the trusted host or
  object-storage boundary if required by policy.
- The repository contains no live KCA LMS synchronization, provider account,
  Render account, or production identity configuration.
- Set `ENVIRONMENT=production` and `DOCUMENT_STORAGE_BACKEND=s3`; verify
  startup settings before accepting uploads.
- Validate the Blueprint and secrets in the target Render workspace, run
  migrations, then exercise health, authorized upload/status/query, citation,
  cross-course denial, and cross-application denial against that deployment.
