# Operations and deployment

## Runtime layout

`render.yaml` defines the API (with the ingestion worker running in the same
process for the free demo) and PostgreSQL database. Deploy the Next.js demo
separately on Vercel from the `frontend` directory. PostgreSQL is the
relational source of truth and stores pgvector embeddings. For this demo, the
API and embedded worker use the local filesystem at
`/tmp/ragbridge-documents`; this avoids an external object-storage account
but is ephemeral on Render.

The Blueprint is configuration only. It has not been applied to a Render
account, and it does not prove an account, secrets, or deployment are ready.
Fill the remaining `sync: false` variables in the Render Dashboard. Required
values include:

- `JWT_ISSUER` and base64-encoded `JWT_PUBLIC_KEY_B64` from the trusted host.
- `GOOGLE_API_KEY` for Gemini embedding and answer providers.
- `CORS_ORIGINS` for the exact deployed frontend origin.
- `DATABASE_URL` is supplied by the Blueprint database connection.

No bucket, object-store endpoint, or AWS credentials are required for this
local-filesystem demo.

### Deploy the frontend on Vercel

1. Import this GitHub repository into Vercel and set the project root directory
   to `frontend`. Vercel detects Next.js from `frontend/vercel.json`.
2. Set `NEXT_PUBLIC_API_URL` to the public base URL of the Render API (for
   example, `https://ragbridge-api.onrender.com`), with no path suffix.
3. Deploy the frontend, then set the Render API's `CORS_ORIGINS` to the
   frontend's exact production origin (for example,
   `https://your-project.vercel.app`, without a trailing slash).
4. Redeploy the Render API after changing `CORS_ORIGINS`. For Vercel preview
   deployments, add each trusted preview origin explicitly; do not use a
   wildcard for production.

The browser-facing `NEXT_PUBLIC_API_URL` is public configuration, not a
secret. Keep provider credentials, database URLs, and JWT verification
settings on Render only. Vercel hosts only the Next.js frontend.

The Blueprint uses Render's free web and database plans for a limited demo.
`RUN_INGESTION_WORKER=true` runs the queue consumer inside the API process, so
no separately billed background worker is provisioned. The worker pauses
whenever Render spins down the free web service; queued documents resume
processing after the API wakes, so ingestion is not always-on. Render's free
Postgres database expires after 30 days. Render's filesystem is ephemeral:
documents written under `/tmp/ragbridge-documents` can be lost when the
service restarts, redeploys, or moves to another instance. This setup is for
demonstration only, not durable document retention. Before production use,
switch to persistent object storage and an appropriate database/service plan.

## Migrations and startup

The API start command applies Alembic migrations before serving HTTP. Review
the migration SQL and take a database backup before production schema changes.
Migrations are forward-only operational actions in a deployment; do not use
an automatic downgrade as a production recovery procedure.

Check:

- `/health` for process liveness and `/ready` for database connectivity.
- Render API and Vercel frontend deployment logs for sanitized failure codes
  and startup failures.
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

Back up PostgreSQL as the relational application dataset. With local
filesystem document storage on Render, uploaded files are not durable and
cannot be restored reliably from a database backup alone. Do not use this
configuration for important or irreplaceable documents.

Before production launch, configure durable object storage and coordinated
database/object backups. Test a restore in a separate environment and verify
that document storage keys, database rows, chunks, and embeddings agree. No
backup schedule, retention period, or restore drill is configured or verified
by this repository.

## Production readiness boundaries

- Configure edge/API rate limiting for upload and query routes before
  exposing the API publicly; the MVP does not include a shared distributed
  rate limiter.
- Malware scanning is not integrated. Scan uploads at the trusted host or
  object-storage boundary if required by policy.
- The repository contains no live KCA LMS synchronization, provider account,
  Render account, or production identity configuration.
- This demo intentionally uses ephemeral local document storage. Switch to
  durable S3-compatible storage before accepting documents that must persist.
- Validate the Blueprint and secrets in the target Render workspace, run
  migrations, then exercise health, authorized upload/status/query, citation,
  cross-course denial, and cross-application denial against that deployment.
