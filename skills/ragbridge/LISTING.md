# Agensi listing draft — RAGBridge RAG Integration Engineer

## Marketplace fields

**Name:** RAGBridge — RAG Integration Engineer

**One-line description:** Add secure, context-aware RAG capabilities to existing applications without rebuilding them. Inspect the codebase, design ingestion and retrieval, integrate grounded AI responses, preserve permissions, and validate the implementation.

## What it does

RAGBridge is a developer-facing skill for retrofitting Retrieval-Augmented Generation (RAG) into existing software systems. It guides an AI coding agent through the engineering work required to connect an application's existing data and workflows to a secure retrieval and generation layer.

The skill helps the agent:

1. Inspect an existing codebase, framework, database, authentication, authorization, storage, queues, and deployment patterns.
2. Identify where RAG fits and when ordinary database queries or keyword search would be more appropriate.
3. Design document ingestion, parsing, chunking, embeddings, vector/hybrid storage, retrieval, reranking, generation, and citations.
4. Implement the integration incrementally using the application's conventions and existing infrastructure.
5. Preserve user, tenant, role, and resource permissions inside retrieval.
6. Add tests for ingestion, retrieval relevance, citation integrity, insufficient evidence, access control, failure handling, and regressions.
7. Produce configuration, architecture, operational, and developer handoff documentation.

## Who it's for

- **Full-stack developers:** add document Q&A and context-aware AI features to an existing web or mobile application.
- **SaaS and product teams:** introduce tenant-aware knowledge retrieval into an established product while preserving existing authentication and business logic.
- **Backend and AI engineers:** design ingestion, embeddings, vector/hybrid retrieval, grounded generation, and evaluation pipelines.
- **Teams modernizing internal systems:** connect policies, manuals, course materials, support content, or operational documents to existing workflows.

## Example requests

- "Inspect this existing Django application and propose the smallest secure RAG integration that fits its architecture."
- "Add document ingestion and permission-filtered semantic retrieval to this FastAPI and PostgreSQL application."
- "Integrate cited, context-grounded answers into this existing Next.js frontend without replacing its authentication."
- "Review this RAG implementation for cross-tenant retrieval leaks and missing evidence handling."
- "Create an implementation plan for adding RAG to our existing LMS."

## How it works

The skill uses the development tools available in the buyer's AI agent: repository and file access, terminal/code execution, and—when connected and authorized—HTTP, database, and deployment tools. It inspects the project before making recommendations or changes, then works in small steps and reports exactly what was implemented and tested.

It is provider-neutral. It reuses the application's existing database, storage, queues, authentication, and model provider where practical. It does not force a fixed framework or vector database.

## Tools and permissions

- **Repository/file read and write:** required to inspect and implement changes.
- **Terminal/code execution:** required for dependency, migration, test, and build commands.
- **HTTP/API client:** optional, for authorized endpoint testing.
- **Database tools:** optional, for schema inspection and migration validation.
- **Deployment/log tools:** optional, for authorized operational checks.
- **Model/embedding integrations:** selected only when needed by the target application's design.

The skill should request only the tools needed for the task. It does not require a RAGBridge-hosted API or RAGBridge credentials. Buyers remain responsible for approving repository changes, external data transfers, production operations, and paid provider calls.

## Requirements

- An AI coding agent with repository/file access and terminal or code execution.
- Access to the target application's development codebase.
- Appropriate development permissions.

The target application's eventual RAG runtime may require a model/embedding provider, vector storage, and other infrastructure. Those are implementation choices, not fixed marketplace dependencies.

## Important limitations

- This is an integration engineering skill, not a hosted RAG service or automatic one-click connector.
- Actual implementation depends on the target codebase and available agent tools.
- Provider-specific credentials and infrastructure for the finished application are not included.
- Tool charges from the buyer's AI agent are governed by the agent platform and are separate from application runtime costs.
- Production readiness, retrieval quality, and cross-agent compatibility must be verified in the target environment.

## Why this is useful

Many applications already have users, data, APIs, permissions, and established workflows but lack context-aware retrieval. RAGBridge helps developers extend those systems with RAG while respecting the architecture and security boundaries already in place.
