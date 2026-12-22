# RAGBridge API contract (repository mapping)

Base URL is the deployed API origin. All protected endpoints use `Authorization: Bearer <host-issued-token>`.

## Public endpoints

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Process liveness | 200 `{"status":"ok"}` |
| GET | `/ready` | Database readiness | 200 ready / 503 not ready |

## Protected endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/collections` | List collections visible to caller |
| GET | `/api/v1/collections/{collection_id}` | Read one authorized collection |
| POST | `/api/v1/collections/{collection_id}/documents` | Upload PDF/DOCX (multipart field `file`) |
| GET | `/api/v1/documents/{document_id}/status` | Read ingestion status |
| POST | `/api/v1/query` | Retrieve evidence and generate grounded answer |

## Query request

```json
{
  "question": "What does the policy say about late submissions?",
  "collection_ids": ["00000000-0000-0000-0000-000000000000"],
  "top_k": 5
}
```

Constraints: question 1–4000 characters after trimming; 1–20 unique collection UUIDs; top_k defaults to 5 and must be 1–10.

## Query response shape

```json
{
  "answer": "Answer grounded in retrieved passages.",
  "status": "answered",
  "citations": [
    {
      "document_id": "00000000-0000-0000-0000-000000000000",
      "filename": "policy.pdf",
      "chunk_id": "00000000-0000-0000-0000-000000000000",
      "page_number": 2,
      "section_title": "Submission",
      "excerpt": "Relevant excerpt..."
    }
  ],
  "request_id": "00000000-0000-0000-0000-000000000000"
}
```

The status is `answered` or `insufficient_evidence`. Do not infer successful answer quality solely from status; inspect citations and evaluate semantic support.

## Collection response

Each collection contains `id`, `name`, `description`, and `external_reference`.

## Upload response

HTTP 202 with `document_id` and `status`. HTTP 202 means accepted/queued, not that parsing and embedding have completed.

## Document status response

Contains `document_id`, `status`, `progress` (currently null), `failure_code`, `created_at`, and `updated_at`.

## Authentication

The API verifies RS256 bearer tokens requiring `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`. The subject must resolve to an active registered user in the active application. The application ID is derived from the verified token; do not invent an `X-App-ID` header.

## Source of truth

Mapped from:
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/collections.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/query.py`
- `backend/app/schemas/collections.py`
- `backend/app/schemas/documents.py`
- `backend/app/schemas/query.py`

Re-check this mapping whenever the backend API changes. The generated FastAPI OpenAPI document is the final contract for a running deployment.
