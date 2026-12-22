# Release validation checklist

## Agensi package rules verified from current docs
- [ ] ZIP is under 50 MB and contains no more than 1,000 files.
- [ ] ZIP contains one top-level folder named for the skill, with `SKILL.md` at that folder's root.
- [ ] `SKILL.md` has valid YAML frontmatter with at least `name` and `description`; keep extra fields only when compatible with target agent parsers.
- [ ] No bundled dependencies, caches, .git folders, unnecessary binaries, secrets, or customer documents.
- [ ] Listing form includes a plain-language summary, 3–6 verb-led capabilities, description, compatibility/permissions, and honest limitations.
- [ ] Creator Mode and a payout method are enabled before publishing a paid skill.

## Package-specific
- [ ] Supporting relative file references resolve within the skill folder.
- [ ] README and listing claims match actual behavior.
- [ ] The ZIP includes only intended distributable files.

## API
- [ ] Compare endpoint paths and schemas with deployed `/openapi.json`.
- [ ] Verify RS256 issuer, audience, expiry, registered user, and app identity.
- [ ] Verify 401/403 and collection-scoped 404 behavior.
- [ ] Verify collection read/contribute permissions.
- [ ] Verify PDF/DOCX upload size and multipart field.
- [ ] Verify 202 means queued, not completed.
- [ ] Verify actual status transitions and failure codes.
- [ ] Verify query constraints, abstention, and citation schema.

## Runtime and security
- [ ] Confirm the target agent runtime can make HTTPS API calls and multipart uploads.
- [ ] Token is held in secure configuration and never echoed.
- [ ] Cross-tenant and prompt-injection cases tested.
- [ ] Upload timeout does not trigger blind duplicate retries.
- [ ] Human reviewers assess answer correctness and citation entailment.
- [ ] End-to-end tests run against a non-production deployment.
- [ ] Test activation and behavior in at least two compatible agent runtimes where possible.

## Listing and release
- [ ] Verify package preview in Agensi.
- [ ] Fill the listing's summary, 3–6 "What it does" bullets, description, technical details, demo, compatibility, categories, tags/use cases, limitations, and FAQ.
- [ ] Set the intended one-time price in the dashboard and connect an eligible payout method.
- [ ] Submit only after owner review and explicit approval.
