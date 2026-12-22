# RAGBridge API contract

The deployed FastAPI `/openapi.json` is authoritative. This mapping is based on current repository source and must be checked against the deployed version before release.

## Authentication

Protected endpoints use `Authorization: Bearer <token>`. Tokens are RS256 verified and require `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`. The subject must resolve to an active registered user/application. Application identity comes from the verified token; no custom app-ID header is documented.

## Public endpoints

| Method | Path | Meaning |
|---|---|---|
| GET | `/health` | Process liveness; returns `{"status":"ok"}` |
| GET | `/ready` | Database readiness; may return 503 |

## Protected endpoints

| Method | Path | Meaning |
|---|---|---|
| GET | `/api/v1/collections` | List collections the identity can read (viewer, contributor, manager, or application administrator) |
| GET | `/api/v1/collections/{collection_id}` | Read one authorized collection |
| POST | `/api/v1/collections/{collection_id}/documents` | Upload multipart field `file`; requires contribute/manager role or application administrator |
| GET | `/api/v1/documents/{document_id}/status` | Read authorized document status; requires read role or application administrator |
| POST | `/api/v1/query` | Permission-filtered retrieval and grounded answer; requires read role on every requested collection |

## Query request

```json
{
  "question": "What does the policy say about late submissions?",
  "collection_ids": ["<UUID from authorized collection listing>"],
  "top_k": 5
}
```

Question: 1–4000 non-whitespace characters. Collection IDs: 1–20 unique UUIDs. top_k: optional integer 1–10, default 5. Extra fields are forbidden.

## Query response

```json
{
  "answer": "Answer grounded in retrieved passages.",
  "status": "answered",
  "citations": [
    {
      "document_id": "<UUID>",
      "filename": "policy.pdf",
      "chunk_id": "<UUID>",
      "page_number": 2,
      "section_title": "Submission",
      "excerpt": "Relevant excerpt..."
    }
  ],
  "request_id": "<UUID>"
}
```

Status is `answered` or `insufficient_evidence`. A citation ID resolving to a retrieved passage does not independently prove semantic entailment.

## Upload and status

Upload returns HTTP 202 with `document_id` and `status`; this means accepted/queued, not indexed. Supported formats in the current backend are PDF and DOCX. The current default upload limit is 10 MiB but deployment configuration can override it.

Document status includes `document_id`, `status`, `progress` (currently null), `failure_code`, `created_at`, and `updated_at`.

## Source files

- `backend/app/api/routes/health.py`
- `backend/app/api/routes/collections.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/query.py`
- `backend/app/schemas/collections.py`
- `backend/app/schemas/documents.py`
- `backend/app/schemas/query.py`


## Relevant HTTP errors

- 400: invalid filename or file content/type mismatch.
- 401: missing or invalid bearer token.
- 403: verified identity does not resolve to an active application/user.
- 404: collection/document missing or inaccessible; query returns a generic not-found response if any requested collection is unauthorized.
- 413: upload exceeds the configured byte limit (default 10 MiB).
- 415: unsupported file extension; only PDF and DOCX are accepted.
- 422: request/schema validation error.
- 503: identity verifier configuration, storage, embedding, or generation dependency unavailable, or document queue persistence failed.


Collection listing exposes only collections the identity can read; it does not return the membership role. The upload endpoint separately enforces contribute/manager permission. There is no documented read-only permission-inspection endpoint in the current API.
