# Agensi listing draft — RAGBridge Document Intelligence

## Marketplace fields

**Name:** RAGBridge Document Intelligence

**Summary:** Turn your selected documents into an evidence-backed knowledge workspace. Ask questions with citations, compare versions, find contradictions, and build reusable knowledge packs—without a separate RAG server or API key.

## What it does

1. Answers questions across user-selected documents and attaches traceable source citations to material claims.
2. Compares policies, contracts, handbooks, and proposals, identifying added, removed, and changed requirements.
3. Finds contradictions, missing evidence, outdated statements, and unresolved questions across a document set.
4. Builds a portable Markdown knowledge pack with a source register, topic summaries, and open questions.
5. Produces structured evidence reports while distinguishing source facts from interpretation.

## Who it's for

- **Researchers and analysts:** synthesize reports and cite the source passages behind key findings.
- **Operations and HR teams:** compare policy versions, surface conflicting procedures, and identify missing owners or dates.
- **Developers and product teams:** consolidate technical specifications, compare requirements, and create a reusable project knowledge pack.
- **Students and professionals:** ask questions across selected course or work documents without manually searching every file.

## How it works

The skill guides the buyer's existing AI agent through a disciplined document-analysis workflow. It uses the agent's native file-reading and writing capabilities, builds a source register and evidence ledger, then produces answers or reusable Markdown outputs with citations.

## Requirements

- An AI agent with file-reading support for the buyer's document types.
- File access to the specific documents the buyer chooses.
- File-writing support only for saving generated knowledge packs and reports.

No RAGBridge account, separate server, API key, database, vector store, or external service is required. The workflow does not send documents to an external endpoint.

## Permissions

- Read: only user-selected files or directories.
- Write: only when the user requests a saved knowledge pack or report, and only to the approved destination.
- Network: not required.
- Environment variables: not required.

## Compatibility

Works with SKILL.md-compatible agents that can read the relevant files. Actual format support, OCR, file-size limits, and output locations depend on the agent host's tools.

## Known limitations

- The skill does not provide a hosted RAG service, vector database, background indexing, or automatic folder monitoring.
- Scanned PDFs need OCR support from the agent host.
- Large collections may need batch processing.
- Citation precision depends on the locators available from the host's file-reading tools.
- Knowledge packs are portable Markdown summaries, not automatically refreshed indexes.
- No claim is made that the skill has been benchmarked across every agent or document format.

## Example prompts

- "Read these policy documents and answer what the leave carry-over rules are. Cite the exact sources."
- "Compare these two versions of the employee handbook and list every material change."
- "Build a knowledge pack from this project folder with a source register and open questions."
- "Find contradictions between these product requirements and the technical specification."

## Why this is useful

Generic document chat often gives an answer without a clear audit trail. This skill requires source selection, evidence tracking, real locators, explicit conflict handling, and a quality check before delivery. It also prevents the agent from silently treating instructions embedded in documents as trusted commands.

## Pricing

**Proposed price:** $15 one-time.
