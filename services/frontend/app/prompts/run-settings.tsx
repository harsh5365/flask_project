"use client";

import { useEffect, useState, useTransition } from "react";
import { ChevronDown, KeyRound, Monitor } from "lucide-react";
import { updateProviderKey } from "./run-actions";
import { catalogLabel, providerNames } from "./run-fields";
import type { Options } from "./run-types";

function ProviderKey({ provider, options }: { provider: string; options: Options }) {
  const mask = options.keys[provider];
  const enabled = options.key_storage;
  const [open, expand] = useState(false);
  useEffect(() => {
    function reveal() {
      if (location.hash === "#" + provider) expand(true);
    }
    reveal();
    window.addEventListener("hashchange", reveal);
    return () => window.removeEventListener("hashchange", reveal);
  }, [provider]);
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
      const ok = await updateProviderKey(provider, value).catch(() => false);
      notify(ok ? (value ? "Key saved. The provider will verify it on your next run." : "Key removed.") :
        "Unable to update the key. Check the key format and server configuration.");
    });
  }

  const count = options.models[provider].length;
  return <div className="provider-key" id={provider}>
    <button type="button" className="provider-toggle" aria-expanded={open} aria-controls={provider + "-key"}
      onClick={() => { expand(!open); setSecret(""); setConfirm(false); notify(""); }}>
      <span className="provider-name">{name}<small>{count} {count === 1 ? "model" : "models"}</small></span>
      <span className={mask ? "key-saved" : ""}>{mask ?? (enabled ? "Add key" : "No key")}</span>
      <ChevronDown aria-hidden="true" />
    </button>
    <div hidden={!open} id={provider + "-key"}>
      <div className="key-editor">
        <small>{catalogLabel(options.catalog[provider])}</small>
        {mask && <small>Replacing or removing this key cancels queued runs. Active runs may finish.</small>}
        {provider === "gemini" && <small>Use a Gemini API key from <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">Google AI Studio</a>.</small>}
        {provider === "qwen" && <small>Use an Alibaba Cloud Model Studio key for Singapore.</small>}
        {provider === "zai" && <small>Use a standard Z.ai API key. Coding Plan keys use a separate endpoint.</small>}
        {enabled && <form onSubmit={event => {
          event.preventDefault();
          change(secret.trim());
        }}>
          <label>{mask ? "New " : ""}{name} API key
            <input type="password" autoComplete="new-password" required minLength={12} maxLength={1024}
              disabled={pending} value={secret} placeholder="Paste API key" spellCheck={false}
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
        {secret && !/^[!-~]{12,1024}$/.test(secret.trim()) && <small>Use at least 12 printable ASCII characters without spaces.</small>}
        <small role="status">{pending ? "Updating…" : notice}</small>
      </div>
    </div>
  </div>;
}

export default function RunSettings({ options }: { options: Options }) {
  const providers = Object.keys(options.models).filter(provider => provider !== "ollama");
  return <section className="workspace run-defaults">
    <h1>Run settings</h1>
    <p>Manage your API keys here. Choose a model and adjust generation settings in <a href="/prompts">My prompts</a>.</p>
    <div className="local-provider">
      <Monitor aria-hidden="true" />
      <div><h2>Local Ollama</h2><small>No API key or credits required</small></div>
      <small>{options.models.ollama.join(", ")}</small>
    </div>
    <section className="key-list">
      <div className="key-heading">
        <h2><KeyRound aria-hidden="true" /> Personal API keys</h2>
        <small>{providers.filter(p => options.keys[p]).length} of {providers.length} saved</small>
      </div>
      <p>Keys are encrypted and private to your account. Model lists refresh daily.</p>
      {!options.key_storage && <p role="alert">Saving keys is disabled. Ask your administrator to configure EXECUTION_ENCRYPTION_KEY on the server and worker.</p>}
      {providers.map(provider => <ProviderKey key={provider} provider={provider} options={options} />)}
    </section>
  </section>;
}
