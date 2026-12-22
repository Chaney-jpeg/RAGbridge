# RAGBridge Knowledge Bridge — Final Validation Report

**Version:** 0.1.0  
**Branch:** `skill/agensi-v0.1.0`  
**Validated commit:** `1ed33a286fb376feb4f4ff16dd26c501b0331cac`  
**GitHub Actions run:** [51114417724](https://github.com/Chaney-jpeg/RAGbridge/actions/runs/51114417724) — success  
**Report date:** 2026-12-22

## Result

The skill package builder, unit tests, archive layout check, and ZIP integrity check passed on the validated commit. The generated ZIP was downloaded from the successful workflow artifact and independently inspected.

This is a **package-validation pass**, not a live RAGBridge integration certification or an Agensi approval.

## Distributable ZIP

Artifact: `ragbridge-knowledge-bridge-v0.1.0.zip`  
Size: 8,902 bytes  
Archive layout: one top-level folder named `ragbridge-knowledge-bridge/`  
Files included:

- `ragbridge-knowledge-bridge/SKILL.md`
- `ragbridge-knowledge-bridge/README.md`
- `ragbridge-knowledge-bridge/config.example.env`
- `ragbridge-knowledge-bridge/references/api-contract.md`
- `ragbridge-knowledge-bridge/references/behavior-tests.md`
- `ragbridge-knowledge-bridge/references/validation-checklist.md`

The ZIP was opened and checked locally after downloading the workflow artifact. The six-entry allowlist matched exactly and `ZipFile.testzip()` returned no integrity error.

The following developer-only files are excluded: `build_package.py`, `tests/`, `COPILOT_FINAL_PROMPT.md`, `LISTING.md`, `CHANGELOG.md`, `FINAL_VALIDATION_REPORT.md`, `docs/`, and repository metadata.

## Automated checks

GitHub Actions run: [RAGBridge skill package — success](https://github.com/Chaney-jpeg/RAGbridge/actions/runs/51114417724)

| Check | Result |
|---|---|
| Package builder unit tests | PASS — 7 tests |
| Frontmatter validation | PASS |
| Required distributable files | PASS |
| Broken relative-link validation | PASS |
| Path traversal link rejection | PASS |
| Symlink rejection | PASS |
| Single top-level skill folder | PASS |
| ZIP exact contents and integrity | PASS |
| Artifact upload | PASS |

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

Important verified details:
- Identity uses RS256 and requires `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`; the issuer, audience, and public key are deployment-configured.
- Missing/invalid tokens return 401; an identity that does not resolve to an active application/user returns 403; verifier configuration failures return 503.
- Collection listing returns read-accessible collections and does not disclose the user's membership role.
- Upload separately requires contribute/manager permission (or application-admin access); an inaccessible collection returns a non-disclosing 404.
- Upload validates PDF/DOCX extension, MIME type, and file signature. The default maximum size is 10 MiB and is configurable.
- Upload returns 202 after the document and ingestion job are queued; this is not an ingestion-complete signal.
- Document status currently returns `progress: null`.
- Query input requires a non-whitespace question, 1–20 unique collection UUIDs, and `top_k` 1–10 (default 5). Query authorization is checked for every collection.
- Query status is `answered` or `insufficient_evidence`; citations are limited to known retrieved chunks, but citation presence alone does not prove semantic entailment.

## Agensi requirements checked

Based on current Agensi creator/submission/security documentation:
- ZIP maximum: 50 MB.
- Package maximum: 1,000 files.
- ZIP structure: one top-level skill folder containing `SKILL.md` and supporting files.
- Required SKILL.md frontmatter: valid YAML with `name` and `description`; the description is trigger-oriented.
- Listing form separately asks for a buyer-facing summary, 3–6 verb-led capabilities, description, compatibility, categories, tags/use cases, permissions, limitations/FAQ, and an example session.
- Paid listings require a connected payout method.

The current package layout and core frontmatter follow those requirements. Agensi's live upload scan, form preview, name-uniqueness check, human review, and final approval have not been performed.

## Outstanding validation — do not mark complete yet

1. **Live API integration:** test health/readiness, valid/invalid/expired tokens, unregistered identity, viewer vs contributor upload, file type/size validation, ingestion transitions/failure codes, query authorization, abstention, and citations against a configured non-production deployment.
2. **Agent compatibility:** run the skill in at least two compatible agent runtimes. Confirm each runtime has HTTPS API request capability and multipart upload support; capability availability varies by host.
3. **Security behavior:** exercise prompt-injection content in retrieved documents, ensure tokens are never exposed, and verify ambiguous upload timeouts do not create duplicate submissions.
4. **Buyer demo:** capture a real request and full result from the non-production integration. The current listing's example is explicitly illustrative and must not be represented as a completed live demonstration.
5. **Agensi listing:** check name availability, upload the ZIP, review detected permissions/hosts, complete all listing fields, set the intended $15 one-time price, and connect a payout method. Submit only after owner review.

## Release decision

**Package:** ready for owner review and non-production integration testing.  
**Marketplace:** not yet ready to submit as a fully demonstrated integration until the outstanding live tests and real example session are completed.  
**Production/API behavior:** no changes were made to backend, database migrations, frontend, or deployment configuration.
