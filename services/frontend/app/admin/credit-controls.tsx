"use client";

import { useActionState, useState, useTransition } from "react";
import { changeModel, grant, savePolicy } from "./credit-actions";

export type Policy = {
  signup: number; rate: number; cap: number; period: "monthly" | "lifetime";
  committed: string; configured: string[]; models: Record<string, string[]>;
};

export function CreditPolicy({ policy }: { policy: Policy }) {
  const [notice, action, pending] = useActionState(savePolicy, "");
  return <>
    <div className="wallet-summary">
      <div>Committed spend<strong>${policy.committed}</strong></div>
      <div>{policy.period === "monthly" ? "Monthly" : "Lifetime"} cap<strong>${policy.cap}</strong></div>
    </div>
    <article>
      <h2>Credit policy</h2>
      <p>Verified accounts receive the signup grant once, including existing accounts on their next visit. Set it to zero to pause new grants.</p>
      <form action={action} className="credit-policy">
        {([["signup", "Signup credits"], ["rate", "Credits per USD"], ["cap", "Spending cap (USD)"]] as const).map(([key, label]) =>
          <label key={key}>{label}<input required type="number" name={key} min={0} max={1000000000} defaultValue={policy[key]} /></label>)}
        <label>Budget period<select name="period" defaultValue={policy.period}>
          <option value="lifetime">Lifetime</option><option value="monthly">Calendar month (UTC)</option>
        </select></label>
        <button className="primary" disabled={pending}>{pending ? "Saving…" : "Save policy"}</button>
        <small role="status">{notice}</small>
      </form>
      <p>Committed spend includes pending reservations. A zero cap or rate blocks new platform runs. Changes leave existing reservations intact.</p>
    </article>
    <article>
      <h2>Platform providers</h2>
      <p>{policy.configured.length ? "Configured providers · " + policy.configured.join(", ") :
        "No platform keys configured. Set PLATFORM_OPENAI_API_KEY or PLATFORM_ANTHROPIC_API_KEY on the API and worker."}</p>
      <div className="version-actions"><a className="secondary" href="/admin?view=models">Manage models</a>
        <a className="secondary" href="/admin?view=users">Grant credits to a user</a></div>
    </article>
  </>;
}

export function Grant({ id, name }: { id: string; name: string }) {
  const [pending, start] = useTransition();
  const [notice, notify] = useState("");
  const [order, review] = useState<{ id: string; amount: number }>();
  const [uncertain, retry] = useState(false);
  function submit() {
    if (!order) return;
    start(async () => {
      try {
        const balance = await grant(id, order.id, order.amount);
        notify(`Granted ${order.amount}. Balance · ${balance}`);
        review(undefined);
        retry(false);
      } catch {
        retry(true);
        notify("Unconfirmed. Retry this grant safely.");
      }
    });
  }
  return <details className="grant">
    <summary>Grant credits</summary>
    {order ? <>
      <p>Grant {order.amount} credits to {name}?</p>
      <button className="primary" disabled={pending} onClick={submit}>{uncertain ? "Retry" : "Confirm"}</button>
      {!uncertain && <button disabled={pending} onClick={() => review(undefined)}>Cancel</button>}
    </> : <form onSubmit={e => {
      e.preventDefault();
      notify("");
      review({ id: crypto.randomUUID(), amount: Number(new FormData(e.currentTarget).get("amount")) });
    }}>
      <label>Credits for {name}<input name="amount" type="number" required min={1} max={Number.MAX_SAFE_INTEGER} /></label>
      <button className="secondary">Review</button>
    </form>}
    <small role="status">{notice}</small>
  </details>;
}

export function ModelToggle({ model, enabled }: { model: string; enabled: boolean }) {
  const [notice, action, pending] = useActionState(changeModel, "");
  return <form action={action}>
    <input name="model" type="hidden" value={model} />
    <input name="enabled" type="hidden" value={String(!enabled)} />
    <button className="secondary" disabled={pending}>{enabled ? "Disable" : "Enable"}</button>
    <small role="status">{notice}</small>
  </form>;
}
