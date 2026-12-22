# Proposed Agensi listing — RAGBridge Knowledge Bridge

**Name:** RAGBridge Knowledge Bridge

**Summary:** Connect an existing RAGBridge deployment to an AI agent for permission-aware document ingestion, collection discovery, and source-cited answers.

**Description:**

RAGBridge Knowledge Bridge lets an AI agent work with an existing RAGBridge knowledge base instead of requiring an application to be rebuilt around a new RAG stack.

It guides the agent through three core workflows:
1. **Discover authorized collections** — list only the knowledge collections available to the authenticated user.
2. **Upload and track documents** — upload supported PDF/DOCX files to an authorized collection and check the real ingestion status.
3. **Ask evidence-grounded questions** — query selected collections and present the answer with citations returned by RAGBridge, or abstain when evidence is insufficient.

Designed for developers and teams that already operate RAGBridge and want to expose its document intelligence to an AI agent.

**Requirements:** a separately deployed RAGBridge API, a valid host-issued RS256 bearer token, and an agent runtime with HTTPS API access. Multipart form-data support is required for document uploads.

**Limitations:** this skill does not host RAGBridge, provision users, issue tokens, or deploy databases/models. Current backend upload support is PDF and DOCX. Live end-to-end validation and marketplace approval are still pending.

**Proposed price:** $15 one-time. Configure the actual price in Agensi's creator dashboard.
