# RAG architecture patterns

Use this reference when designing a RAG integration for an existing application. These are decision patterns, not mandatory technologies.

## Reference data flow

Existing application sources → authorized ingestion → parsing and metadata → chunking → embeddings → vector/hybrid index → permission-filtered retrieval → context assembly → grounded generation → cited response.

The integration should attach to the application's existing identity, authorization, storage, API, and user-interface boundaries.

## Choose the simplest suitable retrieval design

- **SQL/keyword search:** prefer it when exact identifiers, structured fields, or simple text matching solve the use case.
- **Vector search:** use when semantic similarity across unstructured text materially improves discovery.
- **Hybrid retrieval:** combine lexical and vector retrieval when exact terms and semantic similarity both matter.
- **Reranking:** add only when retrieval evaluation shows that candidate ordering needs improvement.

Do not add a vector database just because the product is described as RAG. Reuse existing infrastructure where it meets scale and operational requirements.

## Ingestion design

Capture source identity, tenant/resource scope, document version, timestamps, content type, and usable locators. Validate files before processing. Make jobs idempotent and retryable. Store enough metadata to update and delete indexed content when the source changes or access is revoked.

Chunk around semantic boundaries such as headings, paragraphs, and tables. Preserve page/section metadata. Tune chunking with representative retrieval cases rather than treating a single chunk size as universal.

## Embedding and generation providers

Select models based on language coverage, quality, latency, cost, privacy, deployment, and compatibility. Keep embedding and generation behind replaceable interfaces. Re-embedding may be required when the embedding model or vector dimensions change; document migration and re-indexing implications.

The target application's runtime provider credentials are distinct from the AI agent's own tool-use balance. Never place application secrets in source code or agent prompts.

## Authorization-aware retrieval

The authenticated server context—not client-supplied IDs or role labels—must determine the user's access scope. Apply tenant, collection, document, and resource filters within the retrieval query before chunk text is returned to generation. Re-check access for updates and deletion. Avoid leaking the existence or metadata of another tenant's resources.

## Grounding and citations

Pass only the most relevant authorized evidence within a bounded context budget. Require the model to abstain when evidence is insufficient. Return citations that resolve to the exact source and real page, section, or chunk locator. A citation existing does not prove the generated claim is entailed; evaluate both retrieval and answer faithfulness.

## Lifecycle and operations

Plan for duplicate detection and idempotency; source updates and versioning; deletion and access revocation; retries and dead-letter behavior; provider outages; storage/index consistency; privacy-safe telemetry; re-indexing after parser, chunking, or embedding changes; backup, restore, and retention policies.

## Evaluation

Separate retrieval evaluation from generation evaluation. Use representative questions with expected source documents and evidence. Review recall/relevance, citation correctness, abstention behavior, authorization filtering, latency, and cost. Passing software tests alone is not proof of answer quality.
