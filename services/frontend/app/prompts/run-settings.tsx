"use client";

import { useState, useTransition } from "react";
import { KeyRound } from "lucide-react";
import { updateProviderKey } from "./run-actions";
import { providerNames } from "./run-fields";
import type { Options } from "./run-types";

function ProviderKey({ provider, mask, enabled }: { provider: string; mask?: string; enabled: boolean }) {
  const [secret, setSecret] = useState("");
  const [notice, notify] = useState("");
  const [confirm, setConfirm] = useState(false);
  const [pending, start] = useTransition();
  const name = providerNames[provider];

  function change(value: string | null) {
    setSecret("");
    setConfirm(false);
    notify("");
    start(async () => {
      const ok = await updateProviderKey(provider, value);
      notify(ok ? (value ? "Key saved. The provider will verify it on your next run." : "Key removed.") :
        "Unable to update the key. Check the key format and server configuration.");
    });
  }

  return <article className="provider-key" id={provider}>
    <div className="row">
      <h2>{name}</h2>
      <small>{mask ?? "No key saved"}</small>
    </div>
    {provider === "gemini" && <small>Use a Gemini API key from <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">Google AI Studio</a>.</small>}
    {provider === "qwen" && <small>Use an Alibaba Cloud Model Studio key for Singapore.</small>}
    {provider === "zai" && <small>Use a standard Z.ai API key. Coding Plan keys use a separate endpoint.</small>}
    {enabled && <form onSubmit={event => {
      event.preventDefault();
      change(secret.trim());
    }}>
      <label>{mask ? "New " : ""}{name} API key
        <input type="password" autoComplete="new-password" required minLength={12} maxLength={1024}
          disabled={pending} value={secret} placeholder="Paste API key"
          onChange={event => { setSecret(event.target.value); notify(""); setConfirm(false); }} />
      </label>
      <button className="primary" disabled={pending || !/^[!-~]{12,1024}$/.test(secret.trim())}>
        {mask ? "Replace key" : "Save key"}
      </button>
    </form>}
    {mask && <div className="version-actions">
      {confirm ? <>
        <button className="secondary" disabled={pending} onClick={() => change(null)}>Confirm removal</button>
        <button className="quiet" onClick={() => setConfirm(false)}>Keep key</button>
      </> : <button className="quiet" disabled={pending} onClick={() => setConfirm(true)}>Remove key</button>}
    </div>}
    <small role="status">{pending ? "Updating…" : notice}</small>
  </article>;
}

export default function RunSettings({ options }: { options: Options }) {
  return <section className="workspace run-defaults">
    <h1>Run settings</h1>
    <h2><KeyRound /> Personal API keys</h2>
    <p>Keys are encrypted and private to your account. Replacing or removing a key cancels queued runs for that provider. Runs already in progress may finish.</p>
    <p>Choose the model, temperature and token limit in <a href="/prompts">your saved prompt</a>. Local Ollama needs no API key.</p>
    {!options.key_storage && <p role="alert">Key storage is disabled. Configure EXECUTION_ENCRYPTION_KEY on the server and execution worker.</p>}
    {Object.keys(options.models).filter(provider => provider !== "ollama").map(provider =>
      <ProviderKey key={provider} provider={provider} mask={options.keys[provider]} enabled={options.key_storage} />
    )}
  </section>;
}
