"use client";

import { useActionState, useEffect, useTransition } from "react";
import { useRouter } from "next/navigation";
import { retryFailure } from "./queue-actions";

export function RefreshQueues() {
  const router = useRouter();
  const [pending, start] = useTransition();
  useEffect(() => {
    const timer = setInterval(() => {
      if (!document.hidden) start(() => router.refresh());
    }, 15000);
    return () => clearInterval(timer);
  }, [router]);
  return <button disabled={pending} onClick={() => start(() => router.refresh())}>
    {pending ? "Refreshing…" : "Refresh"}
  </button>;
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
