# Copilot task: final RAGBridge Agensi skill validation and packaging

You are working in the repository `Chaney-jpeg/RAGbridge`, branch `skill/agensi-v0.1.0`.

## Context

An initial Agensi-oriented agent skill has already been authored under `skills/ragbridge/`. The package is intended to be a one-time paid ($15 proposed) skill that lets an agent interact with an already deployed RAGBridge API. It is NOT a hosted service and does NOT provision a backend, database, model credentials, or JWT identities.

The package currently documents these source-verified API operations:
- `GET /health`
- `GET /ready`
- `GET /api/v1/collections`
- `GET /api/v1/collections/{collection_id}`
- `POST /api/v1/collections/{collection_id}/documents` (multipart field `file`, PDF/DOCX)
- `GET /api/v1/documents/{document_id}/status`
- `POST /api/v1/query`

Protected routes use a host-issued RS256 bearer token requiring `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`. The backend derives app/user identity from the token. HTTP 202 on upload means queued/accepted, not completed. Query responses contain `answered` or `insufficient_evidence` plus citations. Citation-ID validation does not prove semantic entailment.

## Your task

Perform a narrowly scoped final validation and packaging pass. Preserve the architecture and avoid unnecessary backend changes.

1. Read every file under `skills/ragbridge/` and compare all endpoint paths, HTTP methods, multipart field names, request/response fields, token requirements, upload formats, and upload size defaults against the actual backend routes, schemas, and config.
2. Check all relative Markdown links and references. Fix broken paths and inaccurate statements.
3. Validate the `SKILL.md` YAML frontmatter against the current official Agensi skill submission requirements **only if those requirements are available from an official source or supplied in this repository**. Do not invent metadata fields, file limits, ZIP structure, or platform requirements. If official requirements are not available, explicitly list the unknowns in your report rather than guessing.
4. Ensure the skill's description clearly states when it should be used. Keep the instruction file concise, actionable, and safe.
5. Confirm the package does not claim to host RAGBridge or support file formats/features the backend does not implement.
6. Add or improve lightweight tests for the package builder if appropriate. Run the builder and verify the resulting ZIP contains only intended distributable skill files, has one clear skill root, and excludes caches, virtual environments, `.git`, secrets, and development-only scripts.
7. Do not include `COPILOT_FINAL_PROMPT.md` or `build_package.py` in the distributable ZIP. The builder script itself should not be inside the generated package.
8. Do not modify backend application code, database migrations, deployment configuration, or frontend code unless you find a concrete API-contract mismatch that makes the skill unusable. If one exists, report it first instead of silently changing backend behavior.
9. Run relevant checks and report exact commands and outcomes. Do not claim a live API integration test unless you actually run one against a configured non-production deployment.
10. Do not merge this branch into `main`, publish to Agensi, set the marketplace price, or use credentials. Those actions require owner review.

## Required deliverables

- A validated distributable ZIP at `skills/ragbridge/dist/ragbridge-knowledge-bridge-v0.1.0.zip`.
- A short report at `skills/ragbridge/FINAL_VALIDATION_REPORT.md` with:
  - files included in the ZIP;
  - backend source files used to verify the API contract;
  - checks run and pass/fail results;
  - any Agensi requirements that remain unverified;
  - runtime capabilities required (HTTPS API calls and multipart upload);
  - known limitations and outstanding live tests.
- A concise summary of all changed files.

## Constraints

- Keep all work on the current branch.
- No speculative feature work.
- No invented endpoint behavior or marketplace rules.
- Do not leak secrets in test output.
- If an essential step cannot be completed, stop and explain precisely what is missing.
