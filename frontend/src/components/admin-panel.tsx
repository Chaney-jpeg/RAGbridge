"use client";

import { useState } from "react";

import {
  listAdminAuditEvents,
  listAdminDocuments,
  listAdminQueries,
} from "@/lib/api";
import type { AdminAuditEvent, AdminDocument, AdminQuery } from "@/lib/api";
import { errorMessage } from "@/lib/messages";

type Activity = {
  documents: AdminDocument[];
  queries: AdminQuery[];
  events: AdminAuditEvent[];
};

export function AdminPanel({ token }: { token: string }) {
  const [activity, setActivity] = useState<Activity | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setBusy(true);
    setError("");
    try {
      const [documents, queries, events] = await Promise.all([
        listAdminDocuments(token),
        listAdminQueries(token),
        listAdminAuditEvents(token),
      ]);
      setActivity({ documents, queries, events });
    } catch (caught) {
      const message = errorMessage(caught);
      setError(
        message === "Resource not found."
          ? "This area is for administrators only."
          : message,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className="panel">
      <summary>Administrator tools</summary>
      <p className="hint">
        Recent activity. Questions and document text are never shown here.
      </p>
      <button
        className="button-secondary"
        disabled={busy}
        onClick={load}
        type="button"
      >
        {busy ? "Loading…" : "Show recent activity"}
      </button>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {activity && (
        <div className="admin-grid">
          <Column
            title="Documents"
            rows={activity.documents.map((item) => [
              item.document_id,
              `${item.status} · ${item.filename}`,
            ])}
          />
          <Column
            title="Questions"
            rows={activity.queries.map((item) => [
              item.request_id,
              `${item.status} · ${item.latency_ms} ms`,
            ])}
          />
          <Column
            title="Audit events"
            rows={activity.events.map((item) => [
              item.event_id,
              `${item.action} · ${item.outcome}`,
            ])}
          />
        </div>
      )}
    </details>
  );
}

function Column({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div>
      <h3>{title}</h3>
      {rows.length === 0 && <p className="admin-row">Nothing yet.</p>}
      {rows.map(([id, text]) => (
        <p className="admin-row" key={id}>
          {text}
        </p>
      ))}
    </div>
  );
}
