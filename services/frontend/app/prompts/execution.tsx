"use client";

import { useEffect, useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Funding, RunCost, credits, useEstimate } from "./run-funding";
import { History, Play, RefreshCw, X } from "lucide-react";
import { changeRun, history, savePreferences, submitRun } from "./run-actions";
import RunOutput from "./run-output";
import { RunFields, valid, providerNames } from "./run-fields";
import type { Run, Options, Settings } from "./run-types";
import type { Prompt } from "./types";

type Props = { prompt: Prompt; values: Record<string, string>; dirty: boolean; options: Options };

export default function Execution({ prompt, values, dirty, options }: Props) {
  const [settings, configure] = useState(options.settings);
  const [live, watch] = useState("");
  const [run, display] = useState<Run | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [expanded, expand] = useState("");
  const [rows, list] = useState<Run[]>([]);
  const [offset, page] = useState(0);
  const [backgroundId, setBackgroundId] = useState("");
  const [notice, notify] = useState("");
  const [pending, start] = useTransition();
  const paid = settings.provider !== "ollama";
  const key = options.keys[settings.provider];
  const router = useRouter();
  const [revision, recheck] = useState(0);
  const platform = settings.funding === "platform";
  const listed = options.models[settings.provider].includes(settings.model);
  const eligible = ["openai", "anthropic"].includes(settings.provider) && options.platform_models.includes(settings.model);
  const unavailable = paid && (platform ? !eligible : !options.key_storage || !key);
  const estimating = listed && paid && !dirty && valid(settings) && (!platform || eligible);
  const quote = useEstimate(prompt.id, prompt.version, values, settings, estimating, revision);
  const stopping = run?.cancel_requested && !run.finished_at;
  const latest = rows.find(item => item.id === backgroundId);
  const hasBackground = rows.some(item => !item.finished_at && item.id !== live);

  function update(next: Settings) {
    configure(next);
    notify("");
    recheck(v => v + 1);
  }

  useEffect(() => {
    if (!hasBackground || (!historyOpen && !latest)) return;
    let active = true;
    const timer = setTimeout(async () => {
      const current = await history(prompt.id, offset);
      if (!active) return;
      if (rows.some(row => !row.finished_at && current.find(item => item.id === row.id)?.finished_at)) {
        recheck(v => v + 1);
        router.refresh();
      }
      list(current);
    }, 3000);
    return () => { active = false; clearTimeout(timer); };
  }, [hasBackground, historyOpen, latest, rows, offset, prompt.id, router]);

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
        recheck(v => v + 1);
        router.refresh();
      }
    };
    source.onerror = () => {
      source.close();
      watch("");
      display(null);
      notify("Live updates stopped. Check run history.");
    };
    return () => source.close();
  }, [live, router]);

  async function refresh(next: number) {
    list(await history(prompt.id, next));
    page(next);
  }

  function launch(background: boolean) {
    start(async () => {
      notify("");
      const result = await submitRun(prompt.id, prompt.version, values, settings);
      recheck(v => v + 1);
      if (!result.id) return notify(result.error ?? "Unable to queue run.");
      display(null);
      watch(background ? "" : result.id);
      setBackgroundId(background ? result.id : "");
      if (background) await refresh(0);
    });
  }

  function change(id: string, action: "cancel" | "delete") {
    start(async () => {
      const ok = await changeRun(id, action);
      notify(ok ? "" : "Run changed or unavailable.");
      if (ok && action === "cancel") recheck(v => v + 1);
      if (action === "delete" && run?.id === id) display(null);
      await refresh(offset);
    });
  }

  const disabled = !listed || pending || dirty || !!live || unavailable || !valid(settings) || (paid && (!quote || !!quote.error));

  return <>
    <div className="run-heading">
      <h2>Run prompt · v{prompt.version}</h2>
      <button className="history-link" aria-haspopup="dialog" onClick={() => {
        setHistoryOpen(true);
        dialog.current?.showModal();
        start(() => refresh(0));
      }}><History /> Run history</button>
    </div>
    <RunFields settings={settings} models={options.models} catalog={options.catalog} thinking_providers={options.thinking_providers} configure={update} />
    {paid && <Funding settings={settings} eligible={eligible} balance={options.balance}
      quote={quote} estimating={estimating} choose={funding => update({ ...settings, funding })}
      retry={() => recheck(v => v + 1)} />}
    <button className="secondary" disabled={!listed || pending || !valid(settings) || (platform && !eligible)} onClick={() => start(async () => {
      const saved = await savePreferences(prompt.id, settings);
      notify(saved ? "Settings saved for this prompt." : "Unable to save prompt settings.");
    })}>Save prompt settings</button>
    {!valid(settings) && <small role="alert">Choose 1–4096 whole tokens and a temperature between 0 and 1.</small>}
    {dirty && <small>Save edits before running or forking.</small>}
    {platform ? <small>{eligible ? `This sends the saved version and inputs to ${providerNames[settings.provider]} using platform credits.` :
      "Choose a personal key or an eligible model to continue."}</small> : unavailable ? <small>
      <a href={`/prompts?view=settings#${settings.provider}`}>Manage {providerNames[settings.provider]} in Run settings</a>
      {options.key_storage ? " to add your API key." : " to check key storage."}
    </small> : <small>{paid ?
      `This sends the version and inputs to ${providerNames[settings.provider]} using your key ${key}. Provider charges may apply.` :
      `Local Ollama uses the preview values. No credits are spent. Available credits · ${credits(options.balance)}`}</small>}
    <div className="version-actions">
      <button className="primary" disabled={disabled} onClick={() => launch(false)}>
        <Play /> {paid ? "Run live" : "Run locally"}
      </button>
      <button className="secondary" disabled={disabled} onClick={() => launch(true)}>Run in background</button>
    </div>
    {latest && <small role="status">Background run · {latest.cancel_requested && !latest.finished_at ?
      "Stopping…" : latest.status}. Open Run history for details.</small>}
    {notice && <small role="status">{notice}</small>}
    {live && <button className="secondary" disabled={pending || stopping} onClick={() => change(live, "cancel")}>{stopping ? "Stopping…" : "Stop run"}</button>}
    {run && <div aria-live="polite"><strong>Version {run.version} · {stopping ? "Stopping…" : run.status}</strong>
      {stopping && <p>Waiting for the worker to save partial output and usage.</p>}
      <RunCost run={run} />
      {run.error && <p>{run.error}</p>}<RunOutput key={run.id} run={run} /></div>}
    <dialog className="run-history" ref={dialog} aria-labelledby="history-title"
      onClose={() => { setHistoryOpen(false); expand(""); }}>
      <header>
        <div><h2 id="history-title">Private run history</h2><p>{prompt.title}</p></div>
        <button className="quiet" aria-label="Refresh run history" disabled={pending}
          onClick={() => start(() => refresh(offset))}><RefreshCw /></button>
        <button className="quiet" aria-label="Close run history" onClick={() => dialog.current?.close()}><X /></button>
      </header>
      {historyOpen && <>
        {pending && <p role="status">Updating runs…</p>}
        {!pending && !rows.length && <p>{offset ? "No older runs." : "No runs yet. Run this prompt to see results here."}</p>}
        {rows.map(item => <div className="history-entry" key={item.id}>
          <button className="history-toggle" aria-expanded={expanded === item.id}
            onClick={() => expand(expanded === item.id ? "" : item.id)}>
            <span><strong>{item.settings.model}</strong>
              <small>v{item.version} · {new Date(item.created_at).toLocaleString()}</small></span>
            <span>{item.cancel_requested && !item.finished_at ? "Stopping…" : item.status}</span>
          </button>
          {expanded === item.id && <div className="history-body">
            <p>{item.settings.provider} · {item.settings.model} · limit {item.settings.max_tokens} · temperature {item.settings.temperature ?? "default"}
              {options.thinking_providers.includes(item.settings.provider) && ` · Thinking ${item.settings.thinking ? "on" : "off"}`}</p>
            <RunCost run={item} />
            <pre>{JSON.stringify(item.inputs, null, 2)}</pre>
            <RunOutput run={item} />
            {item.error && <p>{item.error}</p>}
            <p>{item.input_tokens ?? "?"} in / {item.output_tokens ?? "?"} out · {item.duration_ms ?? "?"} ms · {item.estimated_usd == null ? "Cost unknown" : "~$" + item.estimated_usd}</p>
            <div className="version-actions">
              {!item.finished_at && <button className="secondary" onClick={() => { display(null); watch(item.id); dialog.current?.close(); }}>Watch</button>}
              <button className="secondary" disabled={pending || (item.cancel_requested && !item.finished_at)} onClick={() => change(item.id, item.finished_at ? "delete" : "cancel")}>
                {item.finished_at ? "Delete" : item.cancel_requested ? "Stopping…" : "Cancel"}
              </button>
            </div>
          </div>}
        </div>)}
        {offset > 0 && <button className="secondary" onClick={() => start(() => refresh(offset - 20))}>Newer</button>}
        {rows.length === 20 && <button className="secondary" onClick={() => start(() => refresh(offset + 20))}>Older</button>}
      </>}
    </dialog>
  </>;
}
