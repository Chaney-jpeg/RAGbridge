# RAGBridge

RAGBridge is a host-integrated document intelligence platform built as a
modular monolith: FastAPI, Next.js/TypeScript, PostgreSQL, and pgvector. The
MVP covers verified identity, course-scoped policy, asynchronous PDF/DOCX
ingestion, permission-filtered retrieval, grounded citations, an LMS reference
flow, operations summaries, an offline evaluation harness, a Render Blueprint
for the backend, and Vercel configuration for the frontend.

The repository does not contain a live KCA LMS integration, production
identity/provider credentials, or deployed Render/Vercel environments. Read
[`docs/kca-lms-demo.md`](docs/kca-lms-demo.md),
[`docs/evaluation.md`](docs/evaluation.md), and
[`docs/operations.md`](docs/operations.md) for the reference boundaries and
remaining production verification.

## Requirements

- Python 3.11 or newer and [uv](https://docs.astral.sh/uv/)
- Node.js 22.12 or newer and npm
- Docker with the Compose plugin for local PostgreSQL/pgvector

## Configure the environment

From the repository root:

```sh
cp .env.example .env
```

Keep `POSTGRES_PASSWORD` and the password in `DATABASE_URL` identical. The
example password is for local development only. Backend settings are loaded
from root `.env` and environment variables:

| Variable | Purpose |
| --- | --- |
| `APP_NAME`, `ENVIRONMENT`, `API_HOST`, `API_PORT` | API runtime configuration |
| `RUN_INGESTION_WORKER` | Run the queue consumer in the API process; enabled by the free Render demo Blueprint |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL` | Local PostgreSQL and async API connection |
| `NEXT_PUBLIC_API_URL`, `CORS_ORIGINS` | Frontend-to-API URL and browser CORS allowlist |
| `JWT_ISSUER`, `JWT_AUDIENCE`, `JWT_PUBLIC_KEY_B64` | Trusted host token verification |
| `DEMO_ENABLED`, `DEMO_JWT_ISSUER`, `DEMO_JWT_PRIVATE_KEY_B64`, `DEMO_JWT_PUBLIC_KEY_B64` | Optional isolated public demo sessions; private key stays server-side |
| `DOCUMENT_STORAGE_BACKEND`, `DOCUMENT_STORAGE_DIR` | Local filesystem document storage |
| `DOCUMENT_STORAGE_BUCKET`, `DOCUMENT_STORAGE_REGION`, `DOCUMENT_STORAGE_ENDPOINT_URL`, `DOCUMENT_STORAGE_PREFIX` | Optional S3-compatible object storage |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Optional object-store credentials (environment only) |
| `MAX_UPLOAD_BYTES` | Upload limit; defaults to 10 MiB |
| `GOOGLE_API_KEY` | Gemini embedding and answer providers |
| `GOOGLE_EMBEDDING_MODEL`, `GOOGLE_EMBEDDING_VERSION`, `GOOGLE_GENERATION_MODEL` | Provider model identities |
| `QUERY_CONTEXT_TOKEN_BUDGET` | Maximum evidence context sent to generation |
| `QUERY_HASH_SECRET` | Optional HMAC key for non-reversible query telemetry fingerprints |

The Google key is required by ingestion and generation; provider-dependent
endpoints return safe 503 responses when it is absent. The JWT public key is
the host issuer's public key; never configure the issuer's private signing
key in RAGBridge.

## Run locally

Start PostgreSQL with pgvector:

```sh
docker compose up -d db
```

Start the API and ingestion worker in separate terminals:

```sh
cd backend
uv sync --group dev
uv run alembic upgrade head
uv run python -m app.run
```

```sh
cd backend
uv run python -m app.modules.ingestion.worker
```

Set `GOOGLE_API_KEY` before the worker processes documents. Start the frontend:

```sh
cd frontend
npm ci
npm run dev
```

Open <http://localhost:3000>. When public demo mode is enabled, choose
**Try the public demo** to create an isolated temporary application, user, and
collection. The API signs a short-lived token server-side; the browser never
receives the private signing key. Alternatively, use the host-integration
section to paste a host-issued bearer token. Load authorized collections,
upload a PDF/DOCX,
refresh ingestion status, and ask a question to view backend-validated
citations. The optional administrator view is available only to users with an
explicit application-admin grant. API docs are at
<http://localhost:8000/docs>; liveness and database readiness are
`/health` and `/ready`.

`DATABASE_URL` accepts the `postgresql://` and `postgres://` URL schemes
supplied by managed Postgres and normalizes them to the async PostgreSQL
driver. Local Compose initializes pgvector; migrations also enable the
extension.

## Identity, policy, and integrations

Protected APIs require a host-signed RS256 token with `iss`, `aud`, `exp`,
`iat`, `sub`, and `app_id`. The API resolves `sub` inside the active
registered application. Roles in tokens and user IDs/roles in request bodies
do not grant access. Persisted collection membership is the course boundary.

The KCA LMS role mapper is a host integration reference, not a live connector.
Students map to viewer only with verified enrollment; lecturers map to
manager only with a verified course assignment; viewers require explicit
sharing. Application administrators are explicitly provisioned by a trusted
operator in `application_administrators`; an LMS role label by itself never
grants global access. See [`docs/kca-lms-demo.md`](docs/kca-lms-demo.md) and the
[step-by-step KCA LMS integration guide](docs/kca-lms-integration-guide.md).

Application-wide administrators can view bounded recent ingestion,
query, and audit summaries. Query telemetry stores no raw questions or
document content; the optional hash is HMAC-SHA256. Upload audit metadata
contains only safe identifiers, MIME type, and byte count.

## Storage and security boundaries

The Render demo uses local files under `/tmp/ragbridge-documents` to avoid
requiring an external object-storage provider. This filesystem is ephemeral:
uploaded files may disappear on service restarts, redeploys, or instance
changes. Use this only for demonstration data. For durable production
document storage, switch to the included S3-compatible adapter and configure
private access, encryption, versioning, lifecycle, and least-privilege
credentials.

Application and membership filters are enforced inside the SQL vector
retrieval before chunk content reaches generation. Retrieved text is
untrusted evidence, never instructions; citations must resolve to retrieved
passages and unsupported answers abstain. The MVP does not yet provide a
shared distributed rate limiter or malware scanner. Public demo creation is
throttled per IP in process memory (best-effort only), so it is not an abuse
control for production traffic. Demo tenant records are currently retained
after token expiry; periodic cleanup and shared rate limiting are required
before a high-traffic public launch. See production readiness notes in
[`docs/operations.md`](docs/operations.md).

## Evaluation and checks

The 20-case versioned evaluation starter set and offline metrics are under
`backend/evaluation/` and `backend/scripts/`. It is marked
`human_reviewed: false` and is not a quality claim. See
[`docs/evaluation.md`](docs/evaluation.md).

Backend, from `backend/`:

```sh
uv run ruff check app alembic tests scripts
uv run ruff format --check app alembic tests scripts
uv run mypy app
uv run pytest
uv run alembic upgrade head --sql
```

Frontend, from `frontend/`:

```sh
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
```

GitHub Actions runs backend and frontend checks on pushes to `main`, pull
requests, and manual dispatch. The Render Blueprint is in `render.yaml`, and
the Vercel frontend config is in `frontend/vercel.json`; applying them requires
connected provider accounts and configured secrets.
No live LMS, Gemini provider, managed PostgreSQL, Render/Vercel deployment,
backup, or restore has been verified from this worktree.
