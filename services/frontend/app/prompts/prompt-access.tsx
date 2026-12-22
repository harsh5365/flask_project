"use client";

import { useState, useTransition } from "react";
import { Bookmark, GitFork, Play } from "lucide-react";
import { applyVersionAction, type PromptOperation } from "./actions";
import type { Prompt } from "./types";

type Props = {
  prompt: Prompt;
  bookmarked: boolean;
  values: Record<string, string>;
  dirty: boolean;
};

export default function PromptAccess({ prompt, bookmarked, values, dirty }: Props) {
  const [pending, start] = useTransition();
  const [result, setResult] = useState<{ error?: string; output?: string }>({});
  function submit(operation: PromptOperation) {
    start(async () => {
      setResult(await applyVersionAction(prompt.id, prompt.version, operation, operation === "run" ? values : {}));
    });
  }
  return (
    <article>
      <h2>Saved version {prompt.version}</h2>
      <div className="version-actions">
        <button className="secondary" disabled={pending} onClick={() => submit(bookmarked ? "remove" : "bookmark")}>
          <Bookmark fill={bookmarked ? "currentColor" : "none"} />
          {bookmarked ? "Remove bookmark" : "Bookmark"}
        </button>
        {prompt.public && (
          <button className="secondary" disabled={pending || dirty} onClick={() => submit("fork")}>
            <GitFork /> Fork
          </button>
        )}
      </div>
      <button className="primary" disabled={pending || dirty} onClick={() => submit("run")}>
        <Play /> Run locally
      </button>
      <small>{dirty ? "Save your edits before running or forking." : "Uses local Qwen with the preview values. No credits are spent."}</small>
      {pending && <small role="status">Working…</small>}
      {result.error && <p role="alert">{result.error}</p>}
      {result.output && <pre aria-live="polite">{result.output}</pre>}
    </article>
  );
}
