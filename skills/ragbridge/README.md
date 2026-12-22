# RAGBridge Agent Skill

**Version:** 0.1.0  
**Status:** Integration draft; API paths checked against repository source, not yet live-tested or validated by Agensi.

RAGBridge lets an existing application provide permission-scoped document ingestion, semantic retrieval, and evidence-grounded answers without replacing its application architecture.

This directory contains agent instructions for a client that calls a separately deployed RAGBridge API. It is not the backend service itself.

## Contents

- `SKILL.md` — agent behavior, security requirements, and current API operations.
- `config.example.env` — configuration variable names only; no secrets.
- `docs/validation-checklist.md` — release and security validation.
- `docs/api-contract.md` — API contract summary mapped from current FastAPI routes and Pydantic schemas.

## Setup

1. Deploy RAGBridge and configure PostgreSQL/pgvector, object storage, and Google provider credentials as described in the repository root README.
2. Configure the integrating host to issue RS256 bearer tokens with the required claims.
3. Set `RAGBRIDGE_BASE_URL` and `RAGBRIDGE_TOKEN` in the agent host's secret manager.
4. Implement HTTP tool calls using the paths and schemas in `SKILL.md` / `docs/api-contract.md`.
5. Test with a non-production application and users with different collection roles.
6. Confirm the target marketplace's exact package manifest, tool schema, and submission requirements before listing.

## Important limitations

- The current API uses host-issued JWT identity; this skill does not provision identities or issue tokens.
- The current repository does not contain an Agensi-specific tool adapter.
- The query API validates that citation IDs refer to retrieved passages, but that alone does not establish semantic entailment. Human evaluation is still required.
- Live provider, storage, database, deployment, and marketplace acceptance tests have not been performed as part of this package creation.
