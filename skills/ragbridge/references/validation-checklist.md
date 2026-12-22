# Release validation checklist

## Package
- [ ] ZIP has exactly one intended skill and a root-level SKILL.md.
- [ ] SKILL.md frontmatter includes valid name and description.
- [ ] Supporting relative file references resolve within the ZIP.
- [ ] README and listing claims match actual behavior.
- [ ] No secrets, .env files, private keys, customer documents, caches, or .git data.

## Agensi listing
- [ ] Name, summary, description, tags, use cases, categories, and price entered accurately.
- [ ] Description states at least three concrete capabilities implemented by the skill.
- [ ] Required permissions and external service dependencies are disclosed.
- [ ] $15 one-time price is set in the dashboard, not embedded as an API requirement.
- [ ] Creator payout method is configured before paid publication.

## API
- [ ] Compare endpoint paths and schemas with deployed /openapi.json.
- [ ] Verify RS256 issuer, audience, expiry, registered user, and app identity.
- [ ] Verify 401/403 and collection-scoped 404 behavior.
- [ ] Verify collection read/contribute permissions.
- [ ] Verify PDF/DOCX upload size and multipart field.
- [ ] Verify 202 means queued, not completed.
- [ ] Verify actual status transitions and failure codes.
- [ ] Verify query constraints, abstention, and citation schema.

## Runtime and security
- [ ] Agent runtime has HTTPS API access and multipart support for uploads.
- [ ] Token is held in secure configuration and never echoed.
- [ ] Cross-tenant and prompt-injection cases tested.
- [ ] Upload timeout does not trigger blind duplicate retries.
- [ ] Human reviewers assess answer correctness and citation entailment.
- [ ] End-to-end tests run against a non-production deployment.

## Release
- [ ] Verify package preview in Agensi.
- [ ] Confirm permissions, compatibility, known limitations, and listing copy.
- [ ] Submit only after owner review and explicit approval.
