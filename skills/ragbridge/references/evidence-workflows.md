# Evidence workflows

These procedures expand the core workflow in `SKILL.md`. Use only the stages needed for the user's request.

## Evidence ledger

Maintain a compact ledger while reading:

| Evidence ID | Source | Locator | Evidence | Type | Confidence |
|---|---|---|---|---|---|
| E001 | S01 | p. 3, "Scope" | Faithful excerpt or paraphrase | Direct statement | High |

Confidence describes how directly and clearly the source supports the recorded point, not whether the source itself is true.

- **High:** explicit, unambiguous statement with a reliable locator.
- **Medium:** relevant evidence exists but wording, context, or locator is incomplete.
- **Low:** indirect, ambiguous, conflicting, or dependent on interpretation.

Do not use confidence labels to disguise missing evidence. Mark unsupported points as "not found".

## Question-answering workflow

1. Restate the question as a set of answerable sub-questions.
2. Identify the selected sources and record them in the source register.
3. Search within the available file-reading tools, then read the full relevant passages.
4. Record evidence for each sub-question.
5. Draft a concise answer with citations attached to each material claim.
6. Check for exceptions, dates, definitions, and contradictory passages.
7. State which parts could not be answered from the source set.

A good answer should make it easy for a reader to verify each claim without repeating the entire research process.

## Document comparison workflow

Use a comparison matrix before writing conclusions:

| Topic | Document A | Document B | Change type | Why it matters |
|---|---|---|---|---|
| Eligibility | Exact statement + locator | Exact statement + locator | Modified | Operational impact, if supported |

Classify each difference:
- Added: appears in B but not A.
- Removed: appears in A but not B.
- Modified: same topic, changed wording or value.
- Moved: materially equivalent text appears in a different section.
- Formatting only: no apparent substantive change.

Check dates, appendices, definitions, tables, footnotes, and exceptions. Similar wording does not necessarily mean identical obligations.

## Conflict and gap audit

For each finding, record:
- finding ID;
- issue type (conflict, gap, stale source, ambiguity, unsupported claim);
- the competing or missing statements;
- source citations;
- impact if the issue remains unresolved;
- question or owner needed to resolve it.

Do not decide which source wins unless the documents explicitly establish authority, effective date, or supersession.

## Knowledge pack maintenance

When building a pack, use stable source labels and evidence IDs. Include a generated-on date only if the host provides a reliable current date. Include a source-set description so readers know what was and was not reviewed.

When updating an existing pack:
1. Inspect the existing output and compare it with the newly selected sources.
2. Identify changed, added, and removed source files.
3. Regenerate affected summaries and citations.
4. Preserve a short change log.
5. Ask before overwriting existing files.

A knowledge pack is a navigable synthesis. The original documents remain authoritative.
