"use client";

import { DragEvent, FormEvent, useCallback, useEffect, useState } from "react";

import { listDocuments, queryDocuments, uploadDocument } from "@/lib/api";
import type { DocumentSummary, QueryResult } from "@/lib/api";
import { errorMessage, failureMessage } from "@/lib/messages";

const REFRESH_MS = 3000;

const STATUS_LABELS: Record<DocumentSummary["status"], string> = {
  queued: "Waiting",
  processing: "Reading…",
  ready: "Ready",
  failed: "Failed",
  deleting: "Removing…",
};

type Props = { token: string; collectionId: string };

export function CourseWorkspace({ token, collectionId }: Props) {
  const [documents, setDocuments] = useState<DocumentSummary[] | null>(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      setDocuments(await listDocuments(token, collectionId));
      setError("");
    } catch (caught) {
      setError(errorMessage(caught));
    }
  }, [token, collectionId]);

  // Load once, then keep checking while any document is still being processed.
  const pending = documents?.some(
    (item) => item.status === "queued" || item.status === "processing",
  );
  useEffect(() => {
    const first = setTimeout(refresh, 0);
    const timer = pending ? setInterval(refresh, REFRESH_MS) : undefined;
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [refresh, pending]);

  return (
    <>
      <Documents
        collectionId={collectionId}
        documents={documents}
        loadError={error}
        onUploaded={refresh}
        token={token}
      />
      <Ask
        collectionId={collectionId}
        hasReadyDocument={
          documents?.some((item) => item.status === "ready") ?? false
        }
        token={token}
      />
    </>
  );
}

function Documents({
  token,
  collectionId,
  documents,
  loadError,
  onUploaded,
}: Props & {
  documents: DocumentSummary[] | null;
  loadError: string;
  onUploaded: () => Promise<void>;
}) {
  const [uploading, setUploading] = useState("");
  const [error, setError] = useState("");

  async function upload(file: File | undefined) {
    if (!file || uploading) return;
    setUploading(file.name);
    setError("");
    try {
      await uploadDocument(token, collectionId, file);
      await onUploaded();
    } catch (caught) {
      // The API hides courses you can read but not add to.
      setError(
        errorMessage(caught) === "Collection not found."
          ? "You can read this course but not add documents to it."
          : errorMessage(caught),
      );
    } finally {
      setUploading("");
    }
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    void upload(event.dataTransfer.files[0]);
  }

  return (
    <section className="panel" aria-labelledby="documents-title">
      <h2 id="documents-title">
        <span className="step">1</span> Your documents
      </h2>

      <label
        className="dropzone"
        onDragOver={(event) => event.preventDefault()}
        onDrop={drop}
      >
        <input
          accept=".pdf,.docx"
          className="visually-hidden"
          disabled={uploading !== ""}
          onChange={(event) => {
            void upload(event.target.files?.[0]);
            event.target.value = "";
          }}
          type="file"
        />
        <strong>
          {uploading ? `Uploading ${uploading}…` : "Choose a file"}
        </strong>
        <span>or drag it here · PDF or Word, up to 10 MB</span>
      </label>

      {(error || loadError) && (
        <p className="alert" role="alert">
          {error || loadError}
        </p>
      )}

      {documents === null && !loadError && <p className="hint">Loading…</p>}
      {documents?.length === 0 && (
        <p className="hint">No documents yet. Add one to get started.</p>
      )}
      <ul className="documents" aria-live="polite">
        {documents?.map((item) => (
          <li key={item.document_id}>
            <span className="filename">{item.filename}</span>
            <span className={`badge ${item.status}`}>
              {STATUS_LABELS[item.status]}
            </span>
            {item.status === "failed" && (
              <span className="failure">
                {failureMessage(item.failure_code)}
              </span>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Ask({
  token,
  collectionId,
  hasReadyDocument,
}: Props & { hasReadyDocument: boolean }) {
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const [result, setResult] = useState<QueryResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ask(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await queryDocuments(token, question, [collectionId]));
      setAsked(question);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="ask-title">
      <h2 id="ask-title">
        <span className="step">2</span> Ask a question
      </h2>
      <form className="stack" onSubmit={ask}>
        <label className="field">
          <span>Your question</span>
          <textarea
            maxLength={4000}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
                event.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder="For example: What is the deadline for the final project?"
            required
            rows={3}
            value={question}
          />
        </label>
        <button
          disabled={busy || !hasReadyDocument || !question.trim()}
          type="submit"
        >
          {busy ? "Looking through your documents…" : "Get answer"}
        </button>
      </form>
      {!hasReadyDocument && (
        <p className="hint">
          You can ask once at least one document shows “Ready”.
        </p>
      )}
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <div aria-live="polite">
        {result && (
          <article className="answer">
            <p className="hint">You asked: {asked}</p>
            {result.status === "insufficient_evidence" && (
              <h3>Not found in your documents</h3>
            )}
            <p className="answer-text">{result.answer}</p>
            {result.citations.length > 0 && (
              <>
                <h3>Where this came from</h3>
                {result.citations.map((citation) => (
                  <details key={citation.chunk_id}>
                    <summary>
                      {citation.filename}
                      {citation.page_number !== null &&
                        `, page ${citation.page_number}`}
                      {citation.section_title && `, ${citation.section_title}`}
                    </summary>
                    <blockquote>{citation.excerpt}</blockquote>
                  </details>
                ))}
              </>
            )}
          </article>
        )}
      </div>
    </section>
  );
}
