# API contract reference

See `references/api-contract.md` in the skill package. This file is retained as a compatibility pointer for repository readers.

The authoritative contract for a running service is its generated FastAPI OpenAPI document. The package's endpoint mapping is based on the current source files:
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/collections.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/query.py`
- `backend/app/schemas/collections.py`
- `backend/app/schemas/documents.py`
- `backend/app/schemas/query.py`

Before a release, compare every method, path, field, status code, and authentication requirement with the deployed `/openapi.json`.
