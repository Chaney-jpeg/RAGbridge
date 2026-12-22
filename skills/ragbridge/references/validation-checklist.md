# Release validation checklist

## Agensi package rules verified from current docs
- [ ] ZIP is under 50 MB for website upload.
- [ ] ZIP contains one intended skill with a valid `SKILL.md` frontmatter block containing at least `name` and `description`.
- [ ] Optional frontmatter listing fields are within limits: summary 300 characters, up to 10 tags, 10 keywords, and 8 use cases.
- [ ] Package contains no more than 1,000 files and no bundled dependencies, caches, or unnecessary binaries.
- [ ] Package is uploaded through the website dashboard for the 50 MB limit; agent-side submission has a stricter 5 MB / 100-file / text-only limit.
- [ ] Listing form includes a plain-language summary, 3–6 verb-led capabilities, description, requirements/permissions, and honest limitations.
- [ ] Creator Mode and a payout method are enabled before publishing a paid skill.

## Package-specific
- [ ] ZIP has a single intended skill and a root-level `SKILL.md`.
- [ ] Supporting relative file references resolve within the ZIP.
- [ ] README and listing claims match actual behavior.
- [ ] No secrets, .env files, private keys, customer documents, caches, or .git data.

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

## Release
- [ ] Verify package preview in Agensi.
- [ ] Confirm permissions, compatibility, known limitations, and listing copy.
- [ ] Set the intended one-time price in the dashboard.
- [ ] Submit only after owner review and explicit approval.
