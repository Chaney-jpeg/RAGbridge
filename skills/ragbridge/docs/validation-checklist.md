# Validation checklist

## Package and marketplace
- [ ] Confirm Agensi's current required directory layout, manifest fields, tool format, limits, and submission rules.
- [ ] Confirm the skill loader accepts this SKILL.md frontmatter and instruction format.
- [ ] Build the marketplace-specific executable adapter if required; this draft is instruction-only.
- [ ] Ensure no credentials, private keys, or customer documents are packaged.

## API integration
- [ ] Compare every endpoint and schema with the deployed `/openapi.json`.
- [ ] Confirm JWT issuer, audience, key rotation, expiry, and app/user provisioning.
- [ ] Verify 401/403 behavior for invalid and unregistered identities.
- [ ] Verify users cannot enumerate or query another application's collections.
- [ ] Verify role-based read/contribute permissions for collection operations.
- [ ] Verify PDF/DOCX and upload-size validation.
- [ ] Verify HTTP 202 is treated as queued, not completed.
- [ ] Verify status polling handles queued, processing, completed, and failed states.
- [ ] Verify query abstention and citations are surfaced without fabrication.

## Adversarial and reliability tests
- [ ] Retrieved prompt-injection text cannot override agent instructions.
- [ ] Malformed API responses never produce fabricated success.
- [ ] Upload network timeouts do not cause duplicate documents through blind retries.
- [ ] Secrets are not exposed in logs, prompts, or error messages.
- [ ] Rate limits, timeouts, and bounded retries are implemented in the actual adapter.
- [ ] Human reviewers assess citation entailment and answer correctness on representative data.

## Release
- [ ] Run end-to-end tests against a non-production deployment.
- [ ] Run the backend and frontend CI suites.
- [ ] Record known limitations and supported host-agent runtime.
- [ ] Update version and changelog.
- [ ] Validate the final package with Agensi before publishing.
