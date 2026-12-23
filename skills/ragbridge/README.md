# RAGBridge — RAG Integration Engineer

**Version:** 0.3.0  
**Status:** Agensi marketplace preparation draft.

RAGBridge helps developers add Retrieval-Augmented Generation (RAG) to software they already have. It is designed to retrofit document ingestion, semantic retrieval, and grounded AI responses into existing applications without forcing an architectural rewrite.

It is a developer-facing integration skill, not a hosted RAG service. The skill guides an AI coding agent through inspecting a codebase, designing an application-appropriate RAG architecture, implementing the integration, preserving existing identity and authorization, and validating the result.

## What it helps build

- Source connectors for existing uploads, storage, databases, or approved APIs.
- Document parsing, chunking, metadata, embeddings, and ingestion workflows.
- Vector or hybrid retrieval using infrastructure appropriate to the host application.
- Context-grounded generation with source citations and insufficient-evidence handling.
- API and frontend integration that follows the existing application's conventions.
- Permission-aware retrieval scoped to the application's users, tenants, roles, or resources.
- Tests, configuration, deployment notes, and operational handoff documentation.

## How it works

The skill first inspects the existing repository and identifies its framework, database, authentication, authorization, storage, queue, model integrations, and deployment patterns. It then proposes or implements the smallest maintainable RAG layer that fits those conventions.

It does not prescribe one fixed stack. It can guide integrations using the application's existing database and vector capabilities, a selected vector store, an existing model provider, or a local model where appropriate. Provider and infrastructure choices are made based on the target system's requirements.

## Tools used

The skill relies on tools available in the buyer's AI agent:
- Repository and file reading/editing.
- Terminal or code execution for project commands and tests.
- HTTP/API tools for authorized endpoint inspection and testing.
- Database/schema tools when explicitly connected and authorized.
- Deployment/log tools when available and authorized.
- Optional model/embedding tools or provider integrations selected for the target application.

Actual tool availability depends on the agent host. The skill does not claim to include or automatically provision a specific vendor integration.

## What buyers need

- An AI coding agent with repository/file access.
- Terminal or code-execution capability for implementation and validation.
- Access to the target application's development environment.
- Permission to inspect and modify the relevant project files.

A database, model provider, vector store, embedding model, and deployment environment are required only when the target application's chosen RAG implementation needs them. The skill itself does not require buyers to connect a RAGBridge-hosted service or provide RAGBridge API credentials.

## Design principles

- Preserve the existing application's architecture, identity system, and business logic.
- Reuse existing database, storage, queues, and model providers where practical.
- Enforce user and tenant authorization inside retrieval, before context reaches generation.
- Keep provider-specific components replaceable.
- Protect secrets and source documents.
- Test retrieval quality, citations, access control, and application regressions.
- Clearly distinguish implemented, tested, proposed, and unverified work.

## Important boundaries

- RAGBridge is not a hosted vector database, managed embedding API, or turnkey deployment platform.
- The skill does not supply paid model/provider accounts, credentials, or infrastructure.
- The target application's runtime may need its own model-provider credentials or local model configuration.
- Tool charges incurred by the buyer's AI agent are governed by that agent platform and are separate from application runtime costs.
- Production migrations, paid provider calls, external data transfer, and deployment require the developer's authorization.
- No claim is made that every framework, database, agent runtime, or provider has been tested.

## Package contents

- `SKILL.md` — integration workflow, security boundaries, and delivery contract.
- `references/rag-architecture-patterns.md` — provider-neutral RAG architecture and design trade-offs.
- `references/integration-playbook.md` — practical assessment, implementation, and validation sequence.
- `references/integration-plan-template.md` — reusable plan and handoff template.

RAGBridge makes RAG integration a structured engineering task: understand the system, add the retrieval layer where it belongs, preserve security, and verify the result.
