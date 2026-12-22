# KCA LMS demonstration boundary

The demo keeps LMS concepts outside the RAGBridge core. The core consumes a
verified host identity and persisted application-scoped collection
memberships; it does not trust role names or user/role values supplied by the
browser.

`app.modules.auth.lms_policy.map_host_role` is a reference mapping for a
trusted LMS adapter:

| Verified host role | Required trusted assignment | RAGBridge grant |
| --- | --- | --- |
| Student | Enrollment in the selected course | `viewer` membership |
| Lecturer | Teaching/management assignment to the selected course | `manager` membership |
| Viewer/guest | Explicit sharing of the selected course | `viewer` membership |
| Administrator | Explicit operator provisioning in `application_administrators` | Application-wide administrator |

The mapper deliberately returns no course grant without a verified
collection assignment. An LMS administrator role alone does not create an
application-wide grant; the host integration/operator must separately
provision that grant in the database. This prevents a role label detached
from a trusted source from widening access.

## Reference request flow

1. The host authenticates the person and signs the agreed RS256 identity
   assertion with `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`.
2. A trusted LMS sync or host adapter resolves the course enrollment or
   lecturer assignment and upserts RAGBridge collection memberships.
3. The user's browser submits the host-issued bearer token to the demo UI.
   The token is held only in page memory and is not stored in browser
   persistence.
4. The API verifies the token, resolves its registered application/user, and
   independently checks membership before each collection/document/query
   operation.
5. pgvector retrieval repeats the application and membership predicates in
   SQL before passage text can reach the answer provider.

The repository includes the policy mapping and a UI/API reference flow; it
does not include KCA LMS credentials, a live LMS API client, enrollment
synchronization, or verified production role claims. Those are host-owner
integration tasks, not live capabilities of this demo.

## Demo-only seeded viewer and bearer token

The no-cost Render demo Blueprint opts into `DEMO_FIXTURES_ENABLED=true`.
After database migrations, API startup idempotently provisions one test
application, one test user, one course collection, and a `viewer` membership.
The deterministic IDs are:

| Record | ID / subject |
| --- | --- |
| Application | `10000000-0000-4000-8000-000000000001` |
| User | `10000000-0000-4000-8000-000000000002` (`ragbridge-demo-student`) |
| Course collection | `10000000-0000-4000-8000-000000000003` (`ragbridge-demo-course`) |

This fixture grants read access only; it creates no administrator grant or
manager/contributor membership. The frontend/API continue to require a
normally verified RS256 token, active application/user records, and persisted
collection authorization. Local environments keep `DEMO_FIXTURES_ENABLED`
false by default. Do not enable the fixture on an institution's production
database. Startup fails rather than replacing records if the fixed IDs or
identifiers conflict with existing data or if the fixture membership was
changed.

Generate an RS256 key on the machine used to mint demo tokens:

```sh
cd backend
uv run python -m scripts.demo_access keygen
```

The private key is written outside the repository at
`~/.config/ragbridge/demo-rs256-private.pem` with owner-only permissions. The
command refuses to overwrite an existing key and prints only its base64 PEM
public key. Keep the private key local and never commit or share it. Set
`JWT_PUBLIC_KEY_B64` and `JWT_ISSUER` as private environment values on the
existing Render API service, then redeploy/restart the API. Use an issuer
string you control and keep it identical between Render and the local `.env`.
Keep `JWT_AUDIENCE=ragbridge`.

To mint a token, place the same `JWT_ISSUER` and `JWT_PUBLIC_KEY_B64` values
in the untracked repository-root `.env` used by the local token tool, and
ensure `JWT_AUDIENCE=ragbridge`. Then run:

```sh
cd backend
uv run python -m scripts.demo_access token
```

The helper verifies that the local private key matches the configured public
key before printing a token for the fixed application and subject. Tokens use
RS256 with `iss`, `aud`, `exp`, `iat`, `sub`, and `app_id`; the default
lifetime is 15 minutes and the maximum is one hour. Paste the token into the
demo UI's bearer-token field; the UI keeps it in page memory. The helper is
local-only and does not add a token-minting API endpoint or accept identity
claims from a browser. A viewer can read authorized collections but cannot
upload or manage content.

## Provisioning an application administrator

After the host application and its user have been provisioned through a
trusted operator process, grant application-wide administration explicitly:

```sql
INSERT INTO application_administrators (application_id, user_id)
VALUES ('<registered-application-uuid>', '<registered-user-uuid>');
```

Do not expose this operation as a public endpoint or allow a browser/request
body to grant itself administrator rights. The admin API exposes bounded
document, query, and audit summaries for that application's explicit
administrators only.
