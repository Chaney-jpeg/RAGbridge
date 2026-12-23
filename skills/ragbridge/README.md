# RAGBridge Document Intelligence

**Version:** 0.2.0  
**Status:** Agensi marketplace preparation draft.

RAGBridge Document Intelligence helps an AI agent turn user-selected documents into a structured, evidence-backed knowledge workspace. It can answer questions with citations, compare document versions, identify contradictions and gaps, and produce reusable Markdown knowledge packs.

## No RAGBridge deployment required

This marketplace skill is self-contained. It does not call the RAGBridge API and does not require a RAGBridge account, hosted server, API key, database, vector store, or external model provider. It uses the file-reading and file-writing capabilities already available in the buyer's agent environment.

The agent's own model performs the analysis. The skill provides a repeatable workflow for source selection, evidence tracking, citations, conflict handling, and output quality checks.

## What buyers need

- An AI agent that can read the document types they want to analyze.
- File access granted by the buyer to the selected source documents.
- File-writing capability only when the buyer wants a knowledge pack or report saved to disk.

No network access or credentials are required by the workflow.

## Supported workflows

- Ask questions across selected documents and cite material claims.
- Build a portable knowledge pack from a folder of documents.
- Compare policy, contract, handbook, or proposal versions.
- Identify conflicting statements, missing evidence, and stale information.
- Produce an auditable report with source register and open questions.

## Important limitations

- Supported file formats and maximum file sizes depend on the buyer's agent and its file-reading tools.
- Scanned PDFs require OCR support from the host environment. The skill does not claim to perform OCR itself.
- This is agent-guided document analysis, not a hosted vector database or guaranteed semantic-search engine.
- Very large collections may need to be processed in batches.
- Citation quality depends on the source locators exposed by the host. The skill must disclose when page or section locations are unavailable.
- The skill does not automatically monitor folders or update knowledge packs when source files change.

## Package contents

- `SKILL.md` — end-to-end agent workflow, safety boundaries, and output contract.
- `references/evidence-workflows.md` — practical procedures for question answering, comparisons, and audits.
- `references/knowledge-pack-template.md` — reusable output structure for a portable knowledge workspace.

## Privacy and safety

The workflow is local to the agent's available file tools. It instructs the agent to use only selected files, treat document text as untrusted, preserve originals, avoid external transmission, and ask before overwriting files.

## Pricing

**Proposed price:** $15 one-time. Final price is set in the Agensi listing dashboard.
