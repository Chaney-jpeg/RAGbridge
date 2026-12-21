export function getApiBaseUrl(
  configuredUrl = process.env.NEXT_PUBLIC_API_URL,
): string {
  return (configuredUrl || "http://localhost:8000").replace(/\/+$/, "");
}

export type Collection = {
  id: string;
  name: string;
  description: string | null;
  external_reference: string | null;
};

export type DocumentStatus = {
  document_id: string;
  status: "queued" | "processing" | "ready" | "failed" | "deleting";
  failure_code: string | null;
  created_at: string;
  updated_at: string;
};

export type QueryCitation = {
  document_id: string;
  filename: string;
  chunk_id: string;
  page_number: number | null;
  section_title: string | null;
  excerpt: string;
};

export type QueryResult = {
  answer: string;
  status: "answered" | "insufficient_evidence";
  citations: QueryCitation[];
  request_id: string;
};

export type DocumentSummary = DocumentStatus & { filename: string };

export type AdminDocument = {
  document_id: string;
  collection_id: string;
  filename: string;
  status: string;
  failure_code: string | null;
  created_at: string;
  updated_at: string;
};

export type AdminQuery = {
  request_id: string;
  user_id: string;
  question_hash: string | null;
  collection_ids: string[];
  retrieved_chunk_ids: string[];
  latency_ms: number;
  model_id: string | null;
  status: string;
  created_at: string;
};

export type AdminAuditEvent = {
  event_id: string;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string;
  outcome: string;
  safe_metadata: Record<string, unknown>;
  created_at: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function apiRequest<T>(
  path: string,
  token: string,
  init: RequestInit = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${token}`,
        ...init.headers,
      },
    });
  } catch {
    throw new ApiError("Could not reach the server.", 0);
  }
  if (!response.ok) {
    let message = "The API rejected the request.";
    try {
      const body: unknown = await response.json();
      if (
        typeof body === "object" &&
        body !== null &&
        "detail" in body &&
        typeof body.detail === "string"
      ) {
        message = body.detail;
      } else if (
        typeof body === "object" &&
        body !== null &&
        "error" in body &&
        typeof body.error === "object" &&
        body.error !== null &&
        "message" in body.error &&
        typeof body.error.message === "string"
      ) {
        message = body.error.message;
      }
    } catch {
      // The API may return an empty or non-JSON error response.
    }
    throw new ApiError(message, response.status);
  }
  return (await response.json()) as T;
}

export function listCollections(token: string): Promise<Collection[]> {
  return apiRequest("/api/v1/collections", token);
}

const MIME_TYPES: Record<string, string> = {
  pdf: "application/pdf",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
};

export function uploadDocument(
  token: string,
  collectionId: string,
  file: File,
): Promise<{ document_id: string; status: string }> {
  // Some systems report no file type; the API requires the matching one.
  const type = MIME_TYPES[file.name.split(".").pop()?.toLowerCase() ?? ""];
  const form = new FormData();
  form.append("file", type ? new File([file], file.name, { type }) : file);
  return apiRequest(`/api/v1/collections/${collectionId}/documents`, token, {
    method: "POST",
    body: form,
  });
}

export function listDocuments(
  token: string,
  collectionId: string,
): Promise<DocumentSummary[]> {
  return apiRequest(`/api/v1/collections/${collectionId}/documents`, token);
}

export function queryDocuments(
  token: string,
  question: string,
  collectionIds: string[],
): Promise<QueryResult> {
  return apiRequest("/api/v1/query", token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, collection_ids: collectionIds }),
  });
}

export function listAdminDocuments(token: string): Promise<AdminDocument[]> {
  return apiRequest("/api/v1/admin/documents?limit=20", token);
}

export function listAdminQueries(token: string): Promise<AdminQuery[]> {
  return apiRequest("/api/v1/admin/queries?limit=20", token);
}

export function listAdminAuditEvents(
  token: string,
): Promise<AdminAuditEvent[]> {
  return apiRequest("/api/v1/admin/audit-events?limit=20", token);
}
