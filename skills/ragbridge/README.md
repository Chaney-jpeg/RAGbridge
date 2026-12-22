# RAGBridge Knowledge Bridge

**Version:** 0.1.0  
**Status:** Marketplace preparation draft. API paths are mapped from repository source but not yet live-tested.

RAGBridge Knowledge Bridge teaches an agent to operate an existing RAGBridge deployment: discover authorized collections, upload supported documents, monitor ingestion, and ask questions grounded in retrieved source material.

## Requirements

- A separately deployed RAGBridge API.
- HTTPS connectivity and a host-issued RS256 bearer token stored in the agent's secure settings.
- An agent runtime with an HTTP/API request capability; multipart form-data support is required for uploads.
- A registered active application and user.

This skill does not host RAGBridge, issue JWTs, provision users, or configure the database, storage, or AI providers. The skill runs inside the buyer's agent; it does not execute on Agensi's servers.

## Package contents

- `SKILL.md` — agent workflow and safety boundaries.
- `README.md` — setup and limitations.
- `config.example.env` — setting names only; no secrets.
- `references/api-contract.md` — API route/schema mapping.
- `references/behavior-tests.md` — expected behavior scenarios, not claimed test results.
- `references/validation-checklist.md` — release checklist.

## Setup

1. Deploy and configure RAGBridge using the repository root README.
2. Configure the integrating host to issue RS256 tokens with required claims.
3. Store `RAGBRIDGE_BASE_URL` and `RAGBRIDGE_TOKEN` in the agent host's secure configuration.
4. Provide HTTPS API request access; uploads additionally need multipart form support.
5. Test with a non-production application and identities with different collection roles.
6. Compare the contract with the deployed `/openapi.json`.

## Limitations

- This is an instruction skill, not a custom executable connector. The target agent must supply API-call capabilities.
- No live deployment, provider, database, storage, marketplace, or end-to-end test has been performed.
- Citation IDs are validated against retrieved passages, but semantic entailment requires human evaluation.
- The current backend accepts PDF/DOCX only. OCR and malware scanning are not part of this package's claims.
