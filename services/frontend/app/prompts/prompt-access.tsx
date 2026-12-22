"use client";

import { useState, useTransition } from "react";
import { Bookmark, Flag, GitFork, Play, Star } from "lucide-react";
import { applyVersionAction, type PromptOperation } from "./actions";
import type { LibraryState, Prompt } from "./types";

type Props = {
  prompt: Prompt;
  state: LibraryState;
  collections: string[];
  values: Record<string, string>;
  dirty: boolean;
};

export default function PromptAccess({ prompt, state, collections, values, dirty }: Props) {
  const [pending, start] = useTransition();
  const [running, setRunning] = useState(false);
  const [name, setName] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [output, setOutput] = useState("");
  const bookmarked = state.saved_in.includes("bookmarks");
  const reported = state.reported_versions.includes(prompt.version);

  function submit(operation: PromptOperation, data: Record<string, string> = {}) {
    setError("");
    if (operation === "run") {
      setRunning(true);
      setOutput("");
    }
    start(async () => {
      const result = await applyVersionAction(prompt.id, prompt.version, operation, data);
      setRunning(false);
      if (result.error) return setError(result.error);
      if (operation === "run") setOutput(result.output ?? "");
      if (operation === "bookmark" && data.collection) setName("");
    });
  }

  return (
    <article className="prompt-access">
      <h2>Saved version {prompt.version}</h2>
      <button className="primary" disabled={pending || dirty} onClick={() => submit("run", values)}>
        <Play /> {running ? "Running locally…" : "Run locally"}
      </button>
      <small>{dirty ? "Save your edits before running or forking." : "Uses local Qwen with the preview values. No credits are spent."}</small>
      {running && <p role="status">Waiting for local Qwen. This can take up to two minutes.</p>}
      {error && <p role="alert">{error}</p>}
      {output && <div aria-live="polite"><h2>Output</h2><pre>{output}</pre></div>}
      <div className="version-actions">
        <button className="secondary" disabled={pending} onClick={() => submit(bookmarked ? "remove" : "bookmark")}>
          <Bookmark fill={bookmarked ? "currentColor" : "none"} />
          {bookmarked ? "Remove bookmark" : "Bookmark"}
        </button>
        {prompt.public && (
          <>
            <button className="secondary" disabled={pending} aria-pressed={state.starred}
              onClick={() => submit(state.starred ? "unstar" : "star")}>
              <Star fill={state.starred ? "currentColor" : "none"} />
              {state.starred ? "Unstar" : "Star"} · {state.stars}
            </button>
            <button className="secondary" disabled={pending || dirty} onClick={() => submit("fork")}>
              <GitFork /> Fork
            </button>
          </>
        )}
      </div>
      <details>
        <summary>Collections</summary>
        <p>Private lists follow the latest version. Find them in <a href="/prompts?view=saved">Bookmarks</a>.</p>
        {collections.map((collection) => {
          const saved = state.saved_in.includes(collection);
          return (
            <label key={collection}>
              <input type="checkbox" checked={saved} disabled={pending}
                onChange={() => submit(saved ? "remove" : "bookmark", { collection })} />
              {collection}
            </label>
          );
        })}
        <form onSubmit={(event) => {
          event.preventDefault();
          submit("bookmark", { collection: name.trim() });
        }}>
          <input aria-label="New collection name" placeholder="New collection name" maxLength={100}
            value={name} onChange={(event) => setName(event.target.value)} required />
          <button className="secondary" disabled={pending || !name.trim() || name.trim() === "bookmarks" || collections.includes(name.trim())}>
            Create and add
          </button>
        </form>
      </details>
      {prompt.public && (reported ? <small role="status">Version {prompt.version} reported.</small> : (
        <details>
          <summary>Report version {prompt.version}</summary>
          <form onSubmit={(event) => {
            event.preventDefault();
            submit("report", { reason });
          }}>
            <label>
              Reason for reporting
              <textarea required maxLength={1000} rows={3} value={reason}
                onChange={(event) => setReason(event.target.value)} />
            </label>
            <button className="secondary" disabled={pending || !reason.trim()}><Flag /> Submit report</button>
          </form>
        </details>
      ))}
      {pending && !running && <small role="status">Working…</small>}
    </article>
  );
}
