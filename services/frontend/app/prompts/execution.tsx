"use client";

import { useEffect, useState, useTransition } from "react";
import { Play } from "lucide-react";
import { changeRun, history, savePreferences, submitRun } from "./run-actions";
import { RunFields, valid, providerNames } from "./run-fields";
import type { Run, Options } from "./run-types";
import type { Prompt } from "./types";

type Props = { prompt: Prompt; values: Record<string, string>; dirty: boolean; options: Options };

export default function Execution({ prompt, values, dirty, options }: Props) {
  const [settings, configure] = useState(options.settings);
  const [live, watch] = useState("");
  const [run, display] = useState<Run | null>(null);
  const [rows, list] = useState<Run[]>([]);
  const [offset, page] = useState(0);
  const [notice, notify] = useState("");
  const [pending, start] = useTransition();
  const paid = settings.provider !== "ollama";
  const key = options.keys[settings.provider];
  const unavailable = paid && (!options.key_storage || !key);

  useEffect(() => {
    if (!live) return;
    const source = new EventSource("/prompts/runs/" + live);
    source.onmessage = event => {
      const item: Run = JSON.parse(event.data);
      display(item);
      list(items => items.map(row => row.id === item.id ? item : row));
      if (item.finished_at) {
        source.close();
        watch("");
      }
    };
    source.onerror = () => {
      source.close();
      watch("");
      display(null);
      notify("Live updates stopped. Check run history.");
    };
    return () => source.close();
  }, [live]);

  async function refresh(next: number) {
    list(await history(prompt.id, next));
    page(next);
  }

  function launch(background: boolean) {
    start(async () => {
      notify("");
      const result = await submitRun(prompt.id, prompt.version, values, settings);
      if (!result.id) return notify(result.error ?? "Unable to queue run.");
      display(null);
      watch(background ? "" : result.id);
      if (background) notify("Queued. Check private run history for progress.");
      await refresh(0);
    });
  }

  function change(id: string, action: "cancel" | "delete") {
    start(async () => {
      const ok = await changeRun(id, action);
      notify(ok ? "" : "Run changed or unavailable.");
      if (action === "delete" && run?.id === id) display(null);
      await refresh(offset);
    });
  }

  const disabled = pending || dirty || !!live || unavailable || !valid(settings);

  return <>
    <RunFields settings={settings} models={options.models} configure={next => {
      configure(next);
      notify("");
    }} />
    <button className="secondary" disabled={pending || !valid(settings)} onClick={() => start(async () => {
      const saved = await savePreferences(prompt.id, settings);
      notify(saved ? "Settings saved for this prompt." : "Unable to save prompt settings.");
    })}>Save prompt settings</button>
    {!valid(settings) && <small role="alert">Choose 1–4096 whole tokens and a temperature between 0 and 1.</small>}
    {dirty && <small>Save edits before running or forking.</small>}
    {unavailable ? <small>
      <a href={`/prompts?view=settings#${settings.provider}`}>Manage {providerNames[settings.provider]} in Run settings</a>
      {options.key_storage ? " to add your API key." : " to check key storage."}
    </small> : <small>{paid ?
      `This sends the version and inputs to ${providerNames[settings.provider]} using your key ${key}. Provider charges may apply.` :
      "Local Qwen uses the preview values. No credits are spent."}</small>}
    <div className="version-actions">
      <button className="primary" disabled={disabled} onClick={() => launch(false)}>
        <Play /> {paid ? "Run live" : "Run locally"}
      </button>
      <button className="secondary" disabled={disabled} onClick={() => launch(true)}>Run in background</button>
    </div>
    {notice && <small role="status">{notice}</small>}
    {live && <button className="secondary" disabled={pending} onClick={() => change(live, "cancel")}>Stop run</button>}
    {run && <div aria-live="polite"><strong>Version {run.version} · {run.status}</strong>
      {run.error && <p>{run.error}</p>}{run.output && <pre>{run.output}</pre>}</div>}
    <details onToggle={e => { if (e.currentTarget.open) start(() => refresh(0)); }}>
      <summary>Private run history</summary>
      <button className="secondary" disabled={pending} onClick={() => start(() => refresh(0))}>Refresh</button>
      {!pending && !rows.length && <p>No runs on this page.</p>}
      {rows.map(item => <details key={item.id}>
        <summary>v{item.version} · {item.status} · {new Date(item.created_at).toLocaleString()}</summary>
        <p>{item.settings.provider} · {item.settings.model} · limit {item.settings.max_tokens} · temperature {item.settings.temperature ?? "default"}</p>
        <pre>{JSON.stringify(item.inputs, null, 2)}</pre>
        {item.output && <pre>{item.output}</pre>}
        {item.error && <p>{item.error}</p>}
        <p>{item.input_tokens ?? "?"} in / {item.output_tokens ?? "?"} out · {item.duration_ms ?? "?"} ms · {item.estimated_usd == null ? "Cost unknown" : "~$" + item.estimated_usd}</p>
        <div className="version-actions">
          {!item.finished_at && <button className="secondary" onClick={() => { display(null); watch(item.id); }}>Watch</button>}
          <button className="secondary" disabled={pending} onClick={() => change(item.id, item.finished_at ? "delete" : "cancel")}>
            {item.finished_at ? "Delete" : "Cancel"}
          </button>
        </div>
      </details>)}
      {offset > 0 && <button className="secondary" onClick={() => start(() => refresh(offset - 20))}>Newer</button>}
      {rows.length === 20 && <button className="secondary" onClick={() => start(() => refresh(offset + 20))}>Older</button>}
    </details>
  </>;
}
