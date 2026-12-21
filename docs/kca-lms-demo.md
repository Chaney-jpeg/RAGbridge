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
