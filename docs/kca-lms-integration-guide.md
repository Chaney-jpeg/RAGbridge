# Connect RAGBridge to KCA LMS: implementation guide

This guide describes the integration to build around the existing KCA LMS
(React + Django + PostgreSQL) and the current RAGBridge API. It is an
implementation plan, not a claim that KCA is already connected.

## 1. Keep the systems separate

- KCA LMS remains the system of record for users, passwords, roles, courses,
  enrollments, and lecturer assignments.
- RAGBridge remains a separate document-intelligence service. It stores
  course documents, chunks, embeddings, collection memberships, and query
  audit metadata.
- The React app never signs identity tokens and never decides permissions.
  Django is the trusted integration boundary between the two systems.

A student's request should travel:

`React → Django → RAGBridge → Django → React`

Do not connect the browser directly to privileged RAGBridge provisioning
operations or expose a signing key in React.

## 2. Register KCA as a RAGBridge application

Create one RAGBridge `applications` row for the KCA LMS installation and
record its UUID as `KCA_RAGBRIDGE_APP_ID` in Django's server environment.
The current repository does not yet expose a public application-registration
endpoint; provision this row through a trusted operator/database migration
process. Do not let a browser create applications.

Each KCA user must also be registered in RAGBridge's `users` table using a
stable external subject such as the immutable Django user primary key. The
pair `(application_id, external_subject_id)` identifies that person across
requests. Do not use an email address if it can change.

## 3. Create one collection per course

Create a RAGBridge `collections` row for each course that needs document
intelligence. Store the RAGBridge collection UUID alongside the KCA course
record, for example in a dedicated Django model:

```python
class RagBridgeCourseLink(models.Model):
    course = models.OneToOneField("courses.Course", on_delete=models.CASCADE)
    collection_id = models.UUIDField(unique=True)
```

The mapping must be one-to-one for each course in the KCA tenant. A course
collection should not be reused by unrelated courses simply because their
names are similar.

## 4. Synchronize trusted permissions

Use Django's enrollment and lecturer-assignment records as the source of
truth. On enrollment, withdrawal, course assignment, or reassignment, update
the corresponding `collection_memberships` row.

| KCA relationship | RAGBridge membership |
| --- | --- |
| Enrolled student | `viewer` |
| Lecturer assigned to course | `manager` |
| Explicitly shared guest | `viewer` |
| KCA administrator | No automatic global grant |

The current policy allows `viewer` to read, and `manager` to read, upload,
and manage a course collection. Do not map every lecturer to every course.
An administrator only receives application-wide RAGBridge administration
when a trusted operator explicitly provisions the
`application_administrators` grant.

**Important implementation boundary:** the current RAGBridge repository
contains the policy and database schema, but not a KCA enrollment-sync
endpoint or a privileged service-account API for membership writes. For the
first KCA pilot, implement a small Django management command or background
task that synchronizes membership using a narrowly scoped, private database
connection/process. Do not add a public endpoint that accepts arbitrary
`user_id`, `role`, or `collection_id` values from the browser. A later
iteration should replace direct database coupling with a dedicated
service-to-service provisioning API.

## 5. Configure Django to sign identity assertions

RAGBridge currently verifies RS256 JWTs. Generate an RSA key pair for the KCA
issuer. Keep the private key only in Django's secret environment; configure
the matching base64-encoded PEM public key in RAGBridge as
`JWT_PUBLIC_KEY_B64`. Agree on a stable issuer string and use the audience
`ragbridge`.

Install a JWT library in the Django backend:

```sh
pip install "PyJWT[crypto]"
```

A simplified token helper:

```python
import time
import jwt
from django.conf import settings


def create_ragbridge_token(user):
    now = int(time.time())
    return jwt.encode(
        {
            "iss": settings.RAGBRIDGE_JWT_ISSUER,
            "aud": "ragbridge",
            "sub": str(user.pk),
            "app_id": settings.KCA_RAGBRIDGE_APP_ID,
            "iat": now,
            "exp": now + 300,
        },
        settings.RAGBRIDGE_JWT_PRIVATE_KEY,
        algorithm="RS256",
    )
```

Use the immutable KCA user ID for `sub`. Keep token lifetime short. Never
accept a token, user ID, role, or app ID supplied by React as proof of
identity. Django should derive the user from its authenticated request and
create the assertion itself.

## 6. Add a Django proxy endpoint for questions

The React app sends a question and course identifier to Django. Django:
1. authenticates the LMS session;
2. checks that the user is currently enrolled in the course;
3. resolves the course's stored RAGBridge collection UUID;
4. signs a short-lived JWT for that user;
5. sends the question to RAGBridge with the bearer token; and
6. returns the answer and citations to React.

Current RAGBridge query contract:

- `POST /api/v1/query`
- Header: `Authorization: Bearer <Django-issued JWT>`
- JSON body:

```json
{
  "question": "Explain the difference between a primary key and a foreign key.",
  "collection_ids": ["<course-collection-uuid>"]
}
```

The API response includes `answer`, `status`, `citations`, and
`request_id`. A citation includes the source filename, page number when
available, section title when available, and evidence excerpt. Render these
citations beside the answer in the LMS interface.

Django must not accept a collection UUID from the browser without resolving
it from the course record and checking enrollment itself. RAGBridge independently
checks the persisted membership again; both checks are intentional.

## 7. Add lecturer document uploads

Build a lecturer-only Django endpoint that accepts PDF/DOCX uploads. Before
forwarding a file, Django verifies that the authenticated lecturer is assigned
to that course. Then send the file to:

- `POST /api/v1/collections/{collection_id}/documents`
- multipart field: `file`
- Header: `Authorization: Bearer <Django-issued JWT>`

The API accepts the upload with HTTP 202 and returns a `document_id` and
status. Poll `GET /api/v1/documents/{document_id}/status` using the same
user's authorized token. The RAGBridge manager membership is what permits
the upload; a student viewer cannot upload.

## 8. Add the React assistant

Add a course-level “Ask course materials” panel to the existing LMS course
page. It should:
- send questions to Django, not directly to RAGBridge;
- show loading, answer, and insufficient-evidence states;
- show citations with filename/page/section/excerpt;
- keep course IDs and permissions server-validated; and
- never store the RAGBridge signing key or private integration credentials.

A good first pilot is one course, one lecturer, and a small set of approved
PDF/DOCX notes. Verify the complete upload → ingestion → query → citation
flow before expanding to all courses.

## 9. Verify the permission boundaries

Before rollout, test at least these cases:

1. An enrolled student can query their course collection.
2. A student cannot query a course they are not enrolled in.
3. A student cannot upload a document.
4. An assigned lecturer can upload to their assigned course.
5. A lecturer cannot upload to another lecturer's course.
6. Removing enrollment removes the RAGBridge membership and access.
7. A forged `role`, `user_id`, or collection ID from React does not grant
   access.
8. A KCA admin does not become a RAGBridge application administrator merely
   because of the LMS role name.

## 10. Deployment configuration and operational notes

Configure Django with the RAGBridge API base URL and application UUID.
Configure RAGBridge with the KCA issuer, audience, and public key. Keep both
systems' secrets in their respective server-side secret stores.

The current Render demo uses ephemeral local document storage. It is suitable
for demonstration data only; uploaded files can disappear after restarts or
redeploys. Before a real KCA pilot with important course materials, configure
durable private object storage, backups, retention, and monitoring.

The public demo's temporary JWT is separate from the KCA issuer and does not
replace host-issued tokens. Never use the public demo issuer or its keys for
KCA production authentication.
