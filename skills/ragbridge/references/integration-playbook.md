# Existing-application RAG integration playbook

## Phase 1 — Assessment

1. Read the project README, dependency manifests, source layout, API routes, database models/migrations, auth middleware, storage adapters, queue setup, and deployment configuration.
2. Run or inspect existing test/build commands before changes when safe.
3. Map the current user and tenant identity model.
4. Identify the exact data sources and workflow where retrieval should appear.
5. Record data sensitivity, corpus size, update frequency, latency, cost, hosting, and provider requirements.

Deliverable: concise current-state assessment and list of unknowns.

## Phase 2 — Design

1. Define source ownership and authorization scope.
2. Choose extraction/parsing and source metadata.
3. Design chunking and locator preservation.
4. Choose embedding and storage options compatible with the current system.
5. Define retrieval filters and whether hybrid search/reranking is justified.
6. Define answer generation, citation format, context budget, and abstention behavior.
7. Define ingestion lifecycle, updates, deletion, retries, and observability.

Deliverable: architecture/data-flow proposal, key trade-offs, and implementation plan.

## Phase 3 — Incremental implementation

1. Add provider-neutral interfaces or adapters where useful.
2. Add schema/migrations using existing project conventions.
3. Implement authorized ingestion and validation.
4. Implement chunking, embedding, and storage.
5. Implement retrieval with authorization filters applied in the database/query.
6. Implement grounded generation and source citations.
7. Add endpoints following existing API patterns.
8. Connect the feature to the existing frontend or workflow.
9. Add configuration examples, logs, and safe failure handling.

Keep changes reviewable. Avoid broad refactors unrelated to RAG.

## Phase 4 — Validation

- Run unit and integration tests for each new component.
- Test valid, invalid, duplicate, changed, and deleted sources.
- Test relevant, irrelevant, and insufficient-evidence queries.
- Verify citations map to real retrieved evidence.
- Test user/tenant isolation and permission changes.
- Test provider and queue failures.
- Run existing regression tests, type checks, lint, and builds.
- Use representative examples to review retrieval relevance and answer faithfulness.

Never report a command as passed unless it was run and its result inspected. Identify unrun tests explicitly.

## Phase 5 — Handoff

Document changed files and architecture decisions; data flow and security boundaries; environment variables and secret setup; migrations and re-indexing steps; local development and test commands; ingestion, deletion, and recovery behavior; known limitations and production readiness tasks.

## Approval checkpoints

Ask before installing dependencies that change project policy or licensing; accessing production data or secrets; sending documents or prompts to a third-party provider; running paid model calls at material cost; destructive migrations or bulk deletion; deploying or modifying production infrastructure.
