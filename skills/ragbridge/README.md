# RAGBridge Knowledge Bridge

**Version:** 0.1.0  
**Status:** Marketplace preparation draft; source-mapped, not yet live-tested or approved by Agensi.

RAGBridge Knowledge Bridge is an agent skill for using an existing RAGBridge deployment. It helps an authorized user discover collections, upload supported documents, monitor ingestion, and ask evidence-grounded questions.

## What this package does

- Lists collections visible to the authenticated user.
- Uploads PDF and DOCX documents to an authorized collection.
- Checks the processing status of an uploaded document.
- Sends questions to authorized collections and presents returned citations.
- Handles authentication, authorization, insufficient-evidence, and dependency errors conservatively.

## Requirements

- A deployed RAGBridge API.
- HTTPS access to that API.
- A host-issued RS256 bearer token configured securely in the agent runtime.
- An agent runtime with an HTTP/API tool; file uploads additionally require multipart form-data support.
- A registered active user and application in RAGBridge.

This package does not include or host RAGBridge itself. It does not issue JWTs, provision users, configure PostgreSQL/pgvector, host files, or provide Google model credentials.

## Package contents

- `SKILL.md` — main instructions and security boundaries.
- `package.json` — package metadata.
- `config.example.env` — names of configuration settings only.
- `references/api-contract.md` — current API contract mapped from repository routes and schemas.
- `references/behavior-tests.md` — representative requests and near-miss cases.
- `references/validation-checklist.md` — pre-release validation.
- `LISTING.md` — proposed marketplace copy; edit to match tested behavior.

## Setup

1. Deploy RAGBridge and configure its database, storage, and model providers as described in the repository root README.
2. Configure the integrating host to issue RS256 bearer tokens with the required claims.
3. Store `RAGBRIDGE_BASE_URL` and `RAGBRIDGE_TOKEN` in the agent host's secret manager.
4. Give the agent an HTTPS API tool capable of bearer authentication. For upload, it must support multipart form data.
5. Test against a non-production application with multiple users and collection roles.
6. Verify the deployed `/openapi.json` before relying on this repository-mapped contract.

## Known limitations

- This is an instruction skill, not an executable Agensi-specific API connector. The connected agent must provide HTTP/API capabilities.
- No live deployment, provider, database, storage, cross-agent compatibility, or end-to-end test has been completed for this package.
- The current query validation checks that citations refer to retrieved passages; it does not prove semantic entailment. Evaluate answer and citation quality with human-reviewed examples.
- OCR, malware scanning, and non-PDF/DOCX ingestion are outside the current documented workflow.
