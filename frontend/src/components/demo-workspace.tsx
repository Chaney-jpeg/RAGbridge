"use client";

import { FormEvent, useState } from "react";

import {
  ApiError,
  createDemoSession,
  listAdminAuditEvents,
  getApiBaseUrl,
  getDocumentStatus,
  listAdminDocuments,
  listAdminQueries,
  listCollections,
  queryDocuments,
  uploadDocument,
} from "@/lib/api";
import type {
  AdminDocument,
  AdminAuditEvent,
  AdminQuery,
  Collection,
  DocumentStatus,
  QueryResult,
} from "@/lib/api";

export function DemoWorkspace() {
  const [token, setToken] = useState("");
  const [isDemo, setIsDemo] = useState(false);
  const [demoExpiresIn, setDemoExpiresIn] = useState<number | null>(null);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [selectedCollection, setSelectedCollection] = useState("");
  const [document, setDocument] = useState<DocumentStatus | null>(null);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<QueryResult | null>(null);
  const [adminDocuments, setAdminDocuments] = useState<AdminDocument[]>([]);
  const [adminQueries, setAdminQueries] = useState<AdminQuery[]>([]);
  const [adminEvents, setAdminEvents] = useState<AdminAuditEvent[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  async function runAction<T>(
    label: string,
    action: () => Promise<T>,
  ): Promise<T | null> {
    setBusy(label);
    setError("");
    try {
      return await action();
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? `${caught.message} (${caught.status})`
          : "The request could not be completed.",
      );
      return null;
    } finally {
      setBusy("");
    }
  }

  async function startPublicDemo() {
    const created = await runAction("demo", createDemoSession);
    if (!created) return;
    setToken(created.access_token);
    setIsDemo(true);
    setDemoExpiresIn(created.expires_in);
    const items = await runAction("collections", () =>
      listCollections(created.access_token),
    );
    if (items) {
      setCollections(items);
      setSelectedCollection(created.collection_id);
      setDocument(null);
      setResult(null);
    }
  }

  async function loadCollections(event?: FormEvent) {
    event?.preventDefault();
    const items = await runAction("collections", () => listCollections(token));
    if (items) {
      setCollections(items);
      setSelectedCollection(items[0]?.id ?? "");
      setDocument(null);
      setResult(null);
    }
  }

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const file = new FormData(form).get("file");
    if (!(file instanceof File) || !selectedCollection) {
      setError("Choose a collection and a PDF or DOCX file.");
      return;
    }
    const accepted = await runAction("upload", () =>
      uploadDocument(token, selectedCollection, file),
    );
    if (accepted) {
      const status = await runAction("status", () =>
        getDocumentStatus(token, accepted.document_id),
      );
      setDocument(status);
      form.reset();
    }
  }

  async function refreshStatus() {
    if (!document) return;
    const status = await runAction("status", () =>
      getDocumentStatus(token, document.document_id),
    );
    if (status) setDocument(status);
  }

  async function askQuestion(event: FormEvent) {
    event.preventDefault();
    if (!selectedCollection) {
      setError("Load and choose an authorized collection first.");
      return;
    }
    const response = await runAction("query", () =>
      queryDocuments(token, question, [selectedCollection]),
    );
    if (response) setResult(response);
  }

  async function loadAdminData() {
    setBusy("admin");
    setError("");
    try {
      const [documents, queries, events] = await Promise.all([
        listAdminDocuments(token),
        listAdminQueries(token),
        listAdminAuditEvents(token),
      ]);
      setAdminDocuments(documents);
      setAdminQueries(queries);
      setAdminEvents(events);
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? `${caught.message} (${caught.status})`
          : "The request could not be completed.",
      );
    } finally {
      setBusy("");
    }
  }

  const apiUrl = getApiBaseUrl();

  return (
    <main className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">RAGBridge · integration demo</p>
          <h1>Course materials, with answers you can verify.</h1>
          <p className="intro">
            Upload authorized course documents, follow processing, and ask
            questions with evidence-linked citations.
          </p>
        </div>
        <a
          className="docs-link"
          href={`${apiUrl}/docs`}
          target="_blank"
          rel="noreferrer"
        >
          API docs
        </a>
      </header>

      <section
        className="panel identity-panel"
        aria-labelledby="identity-title"
      >
        <div className="panel-heading">
          <div>
            <p className="step">01 / Identity</p>
            <h2 id="identity-title">Start exploring RAGBridge</h2>
          </div>
          <span className="privacy-note">Temporary token · memory only</span>
        </div>
        <button
          disabled={busy !== ""}
          onClick={startPublicDemo}
          type="button"
        >
          {busy === "demo" || busy === "collections"
            ? "Preparing demo…"
            : "Try the public demo"}
        </button>
        <p className="hint">
          Starts a private, temporary workspace for this visit. Your demo
          token expires automatically.
        </p>
        <details className="host-integration">
          <summary>Already have a host-issued token?</summary>
          <form className="identity-form" onSubmit={loadCollections}>
            <label className="field grow">
              <span>Host-issued bearer token</span>
              <input
                autoComplete="off"
                onChange={(event) => {
                  setToken(event.target.value);
                  setIsDemo(false);
                }}
                placeholder="Paste a host-issued JWT"
                type="password"
                value={token}
              />
            </label>
            <button disabled={!token || busy !== ""} type="submit">
              {busy === "collections" ? "Loading…" : "Load my collections"}
            </button>
          </form>
          <p className="hint">
            Host tokens stay in this tab and are not saved in browser storage.
          </p>
        </details>
      </section>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {collections.length > 0 && (
        <section className="panel" aria-labelledby="materials-title">
          <div className="panel-heading">
            <div>
              <p className="step">02 / Materials</p>
              <h2 id="materials-title">Upload and processing status</h2>
            </div>
          </div>
          <label className="field">
            <span>Authorized collection</span>
            <select
              onChange={(event) => {
                setSelectedCollection(event.target.value);
                setDocument(null);
                setResult(null);
              }}
              value={selectedCollection}
            >
              {collections.map((collection) => (
                <option key={collection.id} value={collection.id}>
                  {collection.name}
                  {collection.external_reference
                    ? ` · ${collection.external_reference}`
                    : ""}
                </option>
              ))}
            </select>
          </label>
          <form className="upload-form" onSubmit={upload}>
            <label className="field grow">
              <span>Course document</span>
              <input
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                name="file"
                required
                type="file"
              />
            </label>
            <button disabled={busy !== ""} type="submit">
              {busy === "upload" ? "Uploading…" : "Upload document"}
            </button>
          </form>
          <p className="hint">
            PDF or DOCX. Processing runs asynchronously; status may take a
            moment to update.
          </p>
          {document && (
            <div className="status-card" aria-live="polite">
              <div>
                <span className={`status-dot ${document.status}`} />
                <strong>{document.status.replaceAll("_", " ")}</strong>
                <span className="muted"> · {document.document_id}</span>
                {document.failure_code && (
                  <p className="failure">Failure: {document.failure_code}</p>
                )}
              </div>
              <button
                className="button-secondary"
                disabled={busy !== ""}
                onClick={refreshStatus}
                type="button"
              >
                {busy === "status" ? "Refreshing…" : "Refresh status"}
              </button>
            </div>
          )}
        </section>
      )}

      {collections.length > 0 && (
        <section className="panel" aria-labelledby="query-title">
          <div className="panel-heading">
            <div>
              <p className="step">03 / Ask</p>
              <h2 id="query-title">Query authorized materials</h2>
            </div>
          </div>
          <form className="query-form" onSubmit={askQuestion}>
            <label className="field">
              <span>Your question</span>
              <textarea
                maxLength={4000}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask something supported by the selected course materials…"
                required
                rows={3}
                value={question}
              />
            </label>
            <button disabled={busy !== "" || !question.trim()} type="submit">
              {busy === "query" ? "Searching…" : "Ask with citations"}
            </button>
          </form>
          {result && (
            <article className="answer" aria-live="polite">
              <div className="answer-label">
                <span>
                  {result.status === "answered"
                    ? "Grounded answer"
                    : "Not enough evidence"}
                </span>
                <span>Request {result.request_id}</span>
              </div>
              <p className="answer-text">{result.answer}</p>
              {result.citations.length > 0 && (
                <div className="citations">
                  <h3>Sources</h3>
                  {result.citations.map((citation) => (
                    <blockquote key={citation.chunk_id}>
                      <strong>{citation.filename}</strong>
                      {citation.page_number !== null &&
                        ` · page ${citation.page_number}`}
                      {citation.section_title && ` · ${citation.section_title}`}
                      <p>{citation.excerpt}</p>
                    </blockquote>
                  ))}
                </div>
              )}
            </article>
          )}
        </section>
      )}

      {token && !isDemo && (
        <section className="panel admin-panel" aria-labelledby="admin-title">
          <div className="panel-heading">
            <div>
              <p className="step">Operations</p>
              <h2 id="admin-title">Application administrator view</h2>
            </div>
            <button
              className="button-secondary"
              disabled={busy !== ""}
              onClick={loadAdminData}
              type="button"
            >
              Load safe diagnostics
            </button>
          </div>
          {(adminDocuments.length > 0 ||
            adminQueries.length > 0 ||
            adminEvents.length > 0) && (
            <div className="admin-grid">
              <div>
                <h3>Recent documents</h3>
                {adminDocuments.map((item) => (
                  <p className="admin-row" key={item.document_id}>
                    <strong>{item.status}</strong> · {item.filename}
                    {item.failure_code && ` · ${item.failure_code}`}
                  </p>
                ))}
              </div>
              <div>
                <h3>Recent queries</h3>
                {adminQueries.map((item) => (
                  <p className="admin-row" key={item.request_id}>
                    <strong>{item.status}</strong> · {item.latency_ms} ms ·{" "}
                    {item.model_id ?? "no model"}
                  </p>
                ))}
              </div>
              <div>
                <h3>Recent audit events</h3>
                {adminEvents.map((item) => (
                  <p className="admin-row" key={item.event_id}>
                    <strong>{item.action}</strong> · {item.outcome} ·{" "}
                    {item.resource_type}
                  </p>
                ))}
              </div>
            </div>
          )}
          <p className="hint">
            Query diagnostics contain identifiers and optional HMAC
            fingerprints, never raw questions or document text.
          </p>
        </section>
      )}

      <footer>
        <span>Access is enforced by the API for every operation.</span>
        <span>
          {isDemo
            ? `Temporary demo · ${Math.floor((demoExpiresIn ?? 0) / 60)} min token`
            : "Host integration · No token persistence"}
        </span>
      </footer>
    </main>
  );
}
