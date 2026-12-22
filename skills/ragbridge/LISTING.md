# Agensi listing draft — RAGBridge Knowledge Bridge

## Marketplace fields

**Name:** RAGBridge Knowledge Bridge

**Summary:** Connect an AI agent to your existing RAGBridge deployment to discover authorized collections, upload documents, and ask questions grounded in source material.

**What it does**
1. **Lists** the knowledge collections available to the authenticated user.
2. **Uploads** PDF and DOCX files to a collection where the user has contribute access.
3. **Tracks** ingestion status and reports processing failures without claiming queued files are already searchable.
4. **Answers** questions using the selected collections and returns citations from retrieved source passages.
5. **Abstains** when RAGBridge reports that the available evidence is insufficient.

**Who it's for**
- **Developers integrating RAG:** expose an existing RAGBridge knowledge base to an AI agent without replacing the application's architecture. Try: "Show me the collections this application can access."
- **Product teams with internal documents:** upload approved PDFs and DOCX files and check when ingestion completes. Try: "Upload this updated handbook to the HR collection and monitor its status."
- **Teams building document-aware assistants:** ask questions against authorized collections and inspect the returned source excerpts. Try: "What does our policy say about late submissions? Show the supporting passages."

## About this skill

### The problem it solves

An application may already have a RAGBridge deployment, but an AI agent still needs a safe, repeatable way to discover its knowledge collections, add supported documents, monitor ingestion, and query the resulting content. This skill gives the agent a documented workflow for those operations.

### How it works

The skill runs inside the buyer's own compatible agent. The agent uses its available HTTPS API capability to call the buyer's existing RAGBridge deployment. RAGBridge continues to enforce identity and collection permissions using a host-issued RS256 bearer token. The skill never issues tokens or bypasses authorization.

### Frameworks and tools

- Existing RAGBridge FastAPI HTTP API.
- HTTPS requests using the agent runtime's API/HTTP capability.
- Multipart form-data for PDF/DOCX uploads.
- Host-issued RS256 bearer-token authentication.

### Why use this instead of prompting it yourself?

The workflow explicitly distinguishes API liveness from database readiness, accepted uploads from completed ingestion, and retrieved citations from proof of semantic entailment. It also defines safe handling for unauthorized resources, insufficient evidence, prompt-injection text in retrieved documents, and ambiguous upload timeouts.

### Use cases

- Discover the collections available to a signed-in application user.
- Upload a policy, handbook, or product manual to an authorized collection.
- Check whether an uploaded document completed ingestion or failed.
- Ask a question over one or more authorized collections and return source citations.

### Known limitations

- Requires an existing, deployed RAGBridge API and an active registered application/user.
- Requires a compatible agent runtime with HTTPS API requests; upload workflows also require multipart form-data.
- Requires a short-lived host-issued RS256 bearer token supplied through secure agent configuration.
- Current document upload support is PDF and DOCX only. The default upload limit is 10 MiB, configurable by deployment.
- Ingestion status currently has no progress percentage.
- This package is an instruction skill, not a hosted service or an executable Agensi-specific connector. The buyer's agent must provide the API-call capability.
- No live deployment integration test or multi-agent compatibility test has yet been completed.
- Citation existence does not prove that an answer is semantically supported; human evaluation remains necessary.

## Technical details

**Required configuration**
- `RAGBRIDGE_BASE_URL`: HTTPS origin for the buyer's deployment.
- `RAGBRIDGE_TOKEN`: short-lived host-issued bearer token.

**Operations documented**
- `GET /health`
- `GET /ready`
- `GET /api/v1/collections`
- `POST /api/v1/collections/{collection_id}/documents`
- `GET /api/v1/documents/{document_id}/status`
- `POST /api/v1/query`

**Permissions and access**
- Network access to the buyer-configured RAGBridge API host.
- Access to the buyer's secure agent configuration for the bearer token.
- No access to unrelated files or services is needed by the documented workflow.

## Compatibility note

Requires an AI agent that can make HTTPS API requests. Multipart form-data support is additionally required to upload PDF/DOCX files. Exact tool availability depends on the agent and its configuration.

## Example session

**Example request (illustrative, not a live test):**

"List the RAGBridge collections available to me, upload the revised employee handbook to the HR collection, tell me when ingestion has completed, then answer: what is the annual leave carry-over policy? Include the source citations."

**Expected workflow:**
1. Check that the configured API origin uses HTTPS and that a host-issued token is available without revealing it.
2. Call the authenticated collection-list endpoint and select the HR collection only if it appears in the returned results.
3. Ask for confirmation before uploading the handbook, then submit it as multipart form data using the documented `file` field.
4. Report the returned document ID and the exact accepted/queued status. Do not describe the file as searchable yet.
5. Check the document status endpoint using the returned document ID. Report the actual status and any failure code.
6. Only after ingestion completes, submit the leave-policy question to the query endpoint and preserve the returned answer/citation relationships.
7. If RAGBridge reports insufficient evidence, state that the available source material did not answer the question.

A real end-to-end example and full result must be captured from a configured non-production deployment before this field is presented as a completed live demonstration.

## FAQ

**Does this skill include a hosted RAG service?**  
No. It operates an existing RAGBridge deployment.

**Does it create or sign authentication tokens?**  
No. The integrating host must issue a valid RS256 bearer token.

**Which files can it upload?**  
PDF and DOCX, subject to the deployment's configured size limit.

**Does HTTP 202 mean the document is ready?**  
No. It means the upload was accepted/queued. Use the status endpoint and wait for a completed state.

**Can it access every collection in an application?**  
No. The backend enforces the authenticated user's collection permissions.

**Can it guarantee that every cited answer is correct?**  
No. It preserves citations returned by RAGBridge, but citation presence alone does not prove semantic entailment.

## Pricing

**Proposed price:** $15 one-time. Set the final price in Agensi's listing dashboard after the creator payout method is configured.
