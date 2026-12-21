# Project status

Last updated: 2026-12-22

## Changed on `claude/easier-ui`

- Rebuilt the web UI: sign in, pick a course, add documents, ask.
- Added `GET /api/v1/collections/{id}/documents`.
- Added `scripts/setup_demo.py` for local sign-in and demo data.
- The ingestion worker now survives failed cycles and parses off the event loop.
- Chunking keeps paragraph and page breaks (chunking version v2).
- Local PostgreSQL listens on localhost only; Render start uses `--no-dev`.

## Verified

- Backend: ruff, mypy and pytest (53 tests).
- Frontend: format, lint, typecheck, tests (7) and production build.
- Browser run against PostgreSQL 16 with pgvector: sign-in, upload, failed
  file, question with citation, admin view, 360px width.
  Gemini was replaced by a stand-in.

## Not verified

- Real Gemini embeddings and answers.
- Docker Compose, Render, Vercel and S3 storage.
- A live LMS or identity provider.

## Open issues

- Documents ingested before chunking v2 keep joined words until re-uploaded.
- No way to delete or retry a document.
- Scanned PDFs are not supported (no OCR).
- No rate limiting or malware scanning.
