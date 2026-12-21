"use client";

import { FormEvent, useState } from "react";

import { listCollections } from "@/lib/api";
import type { Collection } from "@/lib/api";
import { errorMessage } from "@/lib/messages";

import { AdminPanel } from "./admin-panel";
import { CourseWorkspace } from "./course-workspace";

type Session = { token: string; collections: Collection[] };

export function DemoWorkspace() {
  // The token lives only in React state, so closing or reloading the tab signs out.
  const [session, setSession] = useState<Session | null>(null);

  return (
    <main className="shell">
      <header className="hero">
        <p className="brand">RAGBridge</p>
        <h1>Ask your course materials.</h1>
        <p className="intro">
          Add your documents, ask a question in your own words, and see exactly
          where each answer came from.
        </p>
      </header>

      {session ? (
        <SignedIn session={session} onSignOut={() => setSession(null)} />
      ) : (
        <SignIn onSignIn={setSession} />
      )}

      <footer>You only see the courses you have been given access to.</footer>
    </main>
  );
}

function SignIn({ onSignIn }: { onSignIn: (session: Session) => void }) {
  const [token, setToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    const trimmed = token.trim();
    setBusy(true);
    setError("");
    try {
      const collections = await listCollections(trimmed);
      onSignIn({ token: trimmed, collections });
    } catch (caught) {
      setError(errorMessage(caught));
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="sign-in-title">
      <h2 id="sign-in-title">Sign in</h2>
      <form className="stack" onSubmit={submit}>
        <label className="field">
          <span>Sign-in token</span>
          <input
            autoComplete="off"
            onChange={(event) => setToken(event.target.value)}
            placeholder="Paste your token here"
            required
            type="password"
            value={token}
          />
        </label>
        <button disabled={busy || !token.trim()} type="submit">
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      <p className="hint">
        Your token is never saved. Reloading this page signs you out.
      </p>
      <details>
        <summary>I don&apos;t have a token</summary>
        <p>
          Your school or application administrator issues it. If you are running
          RAGBridge on your own computer, run this in the <code>backend</code>{" "}
          folder and paste the result:
        </p>
        <pre>uv run python -m scripts.setup_demo</pre>
      </details>
    </section>
  );
}

function SignedIn({
  session,
  onSignOut,
}: {
  session: Session;
  onSignOut: () => void;
}) {
  const { token, collections } = session;
  const [selected, setSelected] = useState(collections[0]?.id ?? "");

  return (
    <>
      <div className="toolbar">
        {collections.length > 0 ? (
          <label className="field grow">
            <span>Course</span>
            <select
              onChange={(event) => setSelected(event.target.value)}
              value={selected}
            >
              {collections.map((collection) => (
                <option key={collection.id} value={collection.id}>
                  {collection.name}
                  {collection.external_reference
                    ? ` (${collection.external_reference})`
                    : ""}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <p className="grow">
            You don&apos;t have any courses yet. Ask your administrator to add
            you to one.
          </p>
        )}
        <button className="button-secondary" onClick={onSignOut} type="button">
          Sign out
        </button>
      </div>

      {/* The key resets documents and answers whenever the course changes. */}
      {selected && (
        <CourseWorkspace collectionId={selected} key={selected} token={token} />
      )}

      <AdminPanel token={token} />
    </>
  );
}
