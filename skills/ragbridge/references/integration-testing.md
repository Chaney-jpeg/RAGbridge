# Non-production API integration test harness

This repository includes an opt-in smoke-test client at `scripts/api_smoke.py`. It uses Python's standard library only and is not part of the buyer-facing skill ZIP.

## Safety defaults

- Uses HTTPS only and refuses URLs containing credentials, query strings, or fragments.
- Sends the bearer token only in the Authorization header.
- Refuses redirects so credentials cannot be forwarded to another host.
- Never prints the token or raw API response bodies.
- Does not upload documents or run model-backed queries unless explicit flags are supplied.
- Uses a random UUID for the unknown-collection 404 check; it does not enumerate collection IDs.

## 1. Prepare a non-production deployment

Use a dedicated test application, test user, and test collection. Do not use production customer documents or a production token. Confirm the deployment's `/openapi.json` matches the repository contract.

Set environment variables in your local shell (do not commit them):

```bash
export RAGBRIDGE_BASE_URL="https://your-staging-api.example.com"
export RAGBRIDGE_TOKEN="your-short-lived-test-token"
```

The token must be a short-lived RS256 token issued by the test host and mapped to an active application/user. Do not paste it into chat, a command-line argument, a ticket, or a log.

## 2. Run read-only checks

From the repository root:

```bash
python skills/ragbridge/scripts/api_smoke.py
```

By default this checks:
- API liveness and database readiness.
- That the collection endpoint rejects missing authentication.
- That the configured token is accepted and the collection response contains UUIDs.
- Query request-schema validation.
- Non-disclosing 404 behavior for a random unknown collection.

Exit code 0 means all checks that were run passed. Exit code 1 means one or more checks failed. Exit code 2 means configuration is incomplete or a requested test could not safely run.

### Invalid or expired token

Set `RAGBRIDGE_TOKEN` to a deliberately invalid or expired test token, then run:

```bash
python skills/ragbridge/scripts/api_smoke.py --expect-auth-failure
```

The authenticated collection request is expected to return 401. Restore a valid token before running the remaining checks.

For a validly signed token whose subject is not registered to an active application/user, use the host's test issuer to create that identity and run:

```bash
python skills/ragbridge/scripts/api_smoke.py --expect-identity-denied
```

The authenticated collection request is expected to return 403.

## 3. Test viewer versus contributor permissions

Use two separate test identities. A viewer must be able to list the test collection but must not be able to upload. A contributor should be allowed to upload.

Prepare a harmless, synthetic PDF or DOCX fixture. Never use a sensitive customer document.

Viewer check (the upload attempt is expected to be denied with 404 and must not create a document):

```bash
python skills/ragbridge/scripts/api_smoke.py \
  --collection-id "$RAGBRIDGE_TEST_COLLECTION_ID" \
  --allow-upload --expect-upload-denied \
  --upload-file "./fixtures/synthetic-test.pdf"
```

Contributor check (this creates a persistent document):

```bash
python skills/ragbridge/scripts/api_smoke.py \
  --collection-id "$RAGBRIDGE_TEST_COLLECTION_ID" \
  --allow-upload --upload-file "./fixtures/synthetic-test.pdf" \
  --poll-seconds 30
```

Set `RAGBRIDGE_TOKEN` to the matching identity's token before each run. The collection ID must appear in that identity's authenticated collection list. The contributor test creates a real document and may incur storage/processing costs. Clean up test data through the deployment's approved administrative process after recording evidence.

The script reports the document ID and observed status. It does not assume that queued means ready. Current document states are `queued`, `processing`, `ready`, `failed`, and `deleting`.

## 4. Test model-backed query behavior

A query may incur embedding/generation provider costs. Use a synthetic document with a known answer and a question whose answer is absent from the collection.

```bash
python skills/ragbridge/scripts/api_smoke.py \
  --collection-id "$RAGBRIDGE_TEST_COLLECTION_ID" \
  --allow-query \
  --question "What is the synthetic fixture's documented retention period?"
```

Record whether the API returns `answered` with citations or `insufficient_evidence` with no citations. Review answer correctness and citation entailment manually; citation presence alone is not proof of semantic support.

## 5. Record evidence

For each run, record the date, deployment version, test identity role, sanitized HTTP status, result, and any request ID. Do not record tokens, private document content, or full response bodies. Test 401, 403 identity resolution, 404 collection authorization, 413 size limit, 415 unsupported extension, 400 signature mismatch, ingestion failures, provider 503s, and cross-tenant isolation using isolated test fixtures and identities.

The harness intentionally does not attempt to create identities, alter roles, delete data, or mutate application configuration. Those setup and cleanup operations belong to the deployment administrator.
