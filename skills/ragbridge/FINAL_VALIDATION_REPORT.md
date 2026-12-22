# RAGBridge Knowledge Bridge — Validation Report

**Version:** 0.1.0  
**Branch:** `skill/agensi-v0.1.0`  
**Package test commit:** `9d7ba96c1b7749a18eda21ed4909b118919fd539`  
**GitHub Actions:** [Run 51115777392 — success](https://github.com/Chaney-jpeg/RAGbridge/actions/runs/51115777392)  
**Report updated:** 2026-12-22

## Result

The package builder and opt-in API smoke-test harness unit tests passed. The distributable ZIP built, passed its exact-content and integrity checks, and was independently downloaded and inspected.

This is a **package/tooling validation pass**, not a live RAGBridge integration certification or Agensi approval.

## Automated test results

GitHub Actions run [51115777392](https://github.com/Chaney-jpeg/RAGbridge/actions/runs/51115777392) completed successfully.

| Test group | Result |
|---|---|
| Package builder tests | PASS — 7 |
| API smoke harness unit tests | PASS — 10 |
| Total automated tests | PASS — 17 |
| Package builder | PASS |
| ZIP exact-content check | PASS |
| ZIP integrity check | PASS |
| Artifact upload | PASS |

The smoke-harness unit tests cover HTTPS-only base URL validation, rejecting embedded credentials/query/fragment/invalid ports, multipart construction and filename sanitization, supported file extensions, bearer-token placement in the Authorization header, and redirect rejection.

## Distributable ZIP

Artifact: `ragbridge-knowledge-bridge-v0.1.0.zip`  
Inner ZIP size: 8,902 bytes  
Inner ZIP SHA-256: `3abbd819ea3336eb2ea8bf9b838945d84b8a99bc7953e18230be1d9dbaddc74b`

The archive contains exactly one top-level folder and six intended files:

- `ragbridge-knowledge-bridge/SKILL.md`
- `ragbridge-knowledge-bridge/README.md`
- `ragbridge-knowledge-bridge/config.example.env`
- `ragbridge-knowledge-bridge/references/api-contract.md`
- `ragbridge-knowledge-bridge/references/behavior-tests.md`
- `ragbridge-knowledge-bridge/references/validation-checklist.md`

The downloaded GitHub Actions artifact was an outer artifact ZIP containing the distributable ZIP. The inner distributable was extracted and independently checked; its six-entry layout matched and `ZipFile.testzip()` returned no integrity error.

The developer-only API smoke harness, its unit tests, integration-testing guide, builder, test fixtures, listing, and report are not included in the buyer ZIP.

## API integration harness

Repository tooling added:
- `skills/ragbridge/scripts/api_smoke.py`
- `skills/ragbridge/tests/test_api_smoke.py`
- `skills/ragbridge/references/integration-testing.md`

The harness uses Python's standard library. It enforces HTTPS, places the token only in the Authorization header, rejects redirects, and does not print credentials or raw response bodies. By default it performs read-only checks. A document upload requires `--allow-upload`; a model-backed query requires `--allow-query`.

It supports separate checks for:
- Invalid/expired token: `--expect-auth-failure` (expected 401).
- Validly signed but unregistered identity: `--expect-identity-denied` (expected 403).
- Viewer upload denial: `--allow-upload --expect-upload-denied` (expected non-disclosing 404).
- Contributor upload: explicit `--allow-upload`, fixture, and collection ID.
- Model-backed query: explicit `--allow-query --question` (may incur provider costs).

**No live API request has been run through this harness yet.** It is ready for use once a non-production HTTPS deployment and test credentials are supplied.

## Backend contract sources reviewed

The skill documentation was compared with the repository's FastAPI routes, Pydantic schemas, identity verifier, upload validation, and collection policy:

- `backend/app/api/routes/health.py`
- `backend/app/api/routes/collections.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/query.py`
- `backend/app/schemas/collections.py`
- `backend/app/schemas/documents.py`
- `backend/app/schemas/query.py`
- `backend/app/api/dependencies.py`
- `backend/app/modules/auth/identity.py`
- `backend/app/modules/auth/policy.py`
- `backend/app/modules/ingestion/files.py`
- `backend/app/core/config.py`
- `backend/app/db/models.py`

Important verified details:
- Identity uses RS256 and requires `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`; issuer, audience, and public key are deployment-configured.
- Missing/invalid tokens return 401; a verified identity that does not resolve to an active application/user returns 403; verifier configuration failures return 503.
- Collection listing returns read-accessible collections and does not disclose the user's membership role.
- Upload separately requires contribute/manager permission (or application-admin access); an inaccessible collection returns a non-disclosing 404.
- Upload validates PDF/DOCX extension, MIME type, and file signature. The default maximum size is 10 MiB and is configurable.
- Upload returns 202 after the document and ingestion job are queued; this is not an ingestion-complete signal.
- Document status progress is currently null; document states include queued, processing, ready, failed, and deleting.
- Query input requires a non-whitespace question, 1–20 unique collection UUIDs, and `top_k` 1–10 (default 5).
- Query status is `answered` or `insufficient_evidence`; citations are limited to known retrieved chunks, but citation presence alone does not prove semantic entailment.

## Outstanding validation — not yet complete

1. **Live API integration:** run the smoke harness against a configured non-production deployment.
2. **Identity and authorization:** test invalid/expired tokens, unregistered identity, viewer versus contributor permissions, and cross-tenant isolation.
3. **Upload behavior:** test valid PDF/DOCX, unsupported extension, invalid signature, configured size limit, queued response, status transitions, and failure codes.
4. **Query behavior:** test a known-answer question, insufficient evidence, citations, and provider failure. Human review is needed for answer correctness and citation entailment.
5. **Security behavior:** test prompt-injection content in retrieved documents and ensure no credentials appear in logs or outputs.
6. **Agent compatibility:** run the skill in at least two compatible agent runtimes and verify HTTPS plus multipart capability.
7. **Buyer demo:** capture a real request and actual result from the non-production integration. The listing example remains illustrative.
8. **Agensi listing:** verify name availability, upload the ZIP, review detected permissions/hosts, complete the listing, set the proposed $15 one-time price, and connect a payout method. Agensi approval remains separate.

## Release decision

**Package:** ready for owner review and non-production integration testing.  
**API integration:** not yet tested live.  
**Marketplace:** not yet submitted or approved.  
**Production:** no changes were made to backend, database migrations, frontend, or deployment configuration.
