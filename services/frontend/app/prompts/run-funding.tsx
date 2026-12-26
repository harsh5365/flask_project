import { useEffect, useState } from "react";
import { estimateRun } from "./run-actions";
import type { Estimate, Run, Settings } from "./run-types";

const amounts = new Intl.NumberFormat("en-US", { maximumFractionDigits: 8 });
export const credits = (value: number) => amounts.format(value);

export function useEstimate(id: string, version: number, values: Record<string, string>,
  settings: Settings, enabled: boolean, revision: number) {
  const [result, setResult] = useState<{ key: string; quote: Estimate }>();
  // Editor recreates its values object on each render. Compare the submitted values.
  const inputs = JSON.stringify(values);
  const key = enabled ? JSON.stringify([id, version, inputs, settings, revision]) : "";
  useEffect(() => {
    if (!key) return;
    let active = true;
    const timer = setTimeout(async () => {
      try {
        const quote = await estimateRun(id, version, JSON.parse(inputs), settings);
        if (active) setResult({ key, quote });
      } catch {
        if (active) setResult({ key, quote: { error: "Could not estimate this run. Try again." } });
      }
    }, 350);
    return () => { active = false; clearTimeout(timer); };
  }, [key, id, version, inputs, settings]);
  return result?.key === key ? result.quote : undefined;
}

export function Funding({ settings, eligible, balance, quote, estimating, choose, retry }: {
  settings: Settings; eligible: boolean; balance: number; quote?: Estimate; estimating: boolean;
  choose: (source: Settings["funding"]) => void; retry: () => void;
}) {
  const platform = settings.funding === "platform";
  return <fieldset className="run-funding">
    <legend>Pay with</legend>
    <label>
      <input type="radio" name="funding" checked={!platform} onChange={() => choose("personal")} />
      Personal API key
    </label>
    <label>
      <input type="radio" name="funding" checked={platform} disabled={!eligible} onChange={() => choose("platform")} />
      Platform credits
    </label>
    {!eligible && <small>Platform credits are unavailable for this model.</small>}
    <div className="run-cost" aria-live="polite">
      <span>Available credits <strong>{credits(quote?.balance ?? balance)}</strong></span>
      {estimating && !quote && <small>Estimating cost…</small>}
      {quote?.usd === null && <small>Price unavailable. Check your provider’s rates before running.</small>}
      {quote?.usd != null && <span>Estimated cost <strong>~${credits(quote.usd)}</strong></span>}
      {quote?.credits != null && <span>To reserve <strong>{credits(quote.credits)} credits</strong></span>}
    </div>
    {quote?.usd != null && <small>Based on the input size and output limit. {platform ?
      "Unused credits return to your balance." : "Your provider determines the final charge."}</small>}
    {quote?.error && <div role="alert">Next run · {quote.error} <button type="button" className="secondary" onClick={retry}>Recheck</button></div>}
  </fieldset>;
}

export function RunCost({ run }: { run: Run }) {
  if (run.settings.provider === "ollama") return <small>Local · No credits spent</small>;
  if (run.settings.funding === "personal") return <small>Personal API key · No platform credits spent</small>;
  return <div className="run-cost">
    <strong>Platform credits</strong>
    {run.reserved_credits != null && <span>Reserved <b>{credits(run.reserved_credits)}</b></span>}
    {run.charged_credits != null && <span>Charged <b>{credits(run.charged_credits)}</b></span>}
    {run.refunded_credits != null && <span>Refunded <b>{credits(run.refunded_credits)}</b></span>}
    {run.charged_credits == null && <small>Awaiting settlement</small>}
  </div>;
}
