"use client";

export default function WorkspaceError({ reset }: { reset: () => void }) {
  return (
    <main className="panel">
      <h1>We couldn’t load your workspace</h1>
      <button className="primary" onClick={reset}>
        Try again
      </button>{" "}
      <a href="/">Go home</a>
    </main>
  );
}
