"use client";

import { useActionState, useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { changeConsumption, retryFailure } from "./queue-actions";

export function RefreshQueues() {
  const router = useRouter();
  const [pending, start] = useTransition();
  const [seconds, setSeconds] = useState(15);
  useEffect(() => {
    if (!seconds) return;
    const timer = setInterval(() => {
      if (!document.hidden) start(() => router.refresh());
    }, seconds * 1000);
    return () => clearInterval(timer);
  }, [router, seconds]);
  return <div className="row queue-refresh">
    <select aria-label="Automatic refresh" value={seconds} onChange={e => setSeconds(Number(e.target.value))}>
      <option value={0}>Manual</option>
      {[5, 15, 30, 60].map(n => <option value={n} key={n}>Every {n}s</option>)}
    </select>
    <button disabled={pending} onClick={() => start(() => router.refresh())}>
    {pending ? "Refreshing…" : "Refresh"}
    </button>
  </div>;
}

export function Consumption({ queue, paused }: { queue: string; paused: boolean }) {
  const [message, submit, pending] = useActionState(changeConsumption, "");
  const action = paused ? "Resume" : "Pause";
  const warning = queue === "maintenance" ? " This also delays dispatch of saved runs and outbox events." : "";
  return (
    <form action={submit} onSubmit={event => {
      if (!paused && !window.confirm(`Pause ${queue}? Running jobs can finish. New jobs will wait.${warning}`)) {
        event.preventDefault();
      }
    }}>
      <input type="hidden" name="queue" value={queue} />
      <input type="hidden" name="action" value={action.toLowerCase()} />
      <button disabled={pending} aria-label={action + " " + queue}>{pending ? "Sending…" : action}</button>
      <small role="status">{message}</small>
    </form>
  );
}

export function Retry({ id, eligible }: { id: string; eligible: boolean }) {
  const [message, submit, pending] = useActionState(retryFailure, "");
  return (
    <form action={submit}>
      <input type="hidden" name="failure" value={id} />
      {eligible && <button disabled={pending}>{pending ? "Sending…" : "Retry"}</button>}
      <span role="status">{message || (!eligible && "—")}</span>
    </form>
  );
}
