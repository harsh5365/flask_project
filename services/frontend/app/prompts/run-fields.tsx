import { useState } from "react";
import type { Options, Settings } from "./run-types";

export const providerNames: Record<string, string> = {
  gemini: "Google Gemini", openrouter: "OpenRouter", qwen: "Qwen", deepseek: "DeepSeek", zai: "Z.ai",
  ollama: "Ollama (local)", openai: "OpenAI", anthropic: "Anthropic",
};

export function valid(settings: Settings) {
  return Number.isInteger(settings.max_tokens) && settings.max_tokens >= 1 && settings.max_tokens <= 4096 &&
    (settings.temperature === null || (settings.temperature >= 0 && settings.temperature <= 1));
}

export function catalogLabel(entry?: Options["catalog"][string]) {
  return entry ? `${entry.source} · Checked ${entry.checked_at.slice(0, 10)}` : "Built-in list · Awaiting first check";
}

export function RunFields({ settings, models, catalog, thinking_providers, configure }: Pick<Options, "settings" | "models" | "catalog" | "thinking_providers"> & { configure: (value: Settings) => void }) {
  const [query, filter] = useState("");
  const names = models[settings.provider];
  const matches = names.filter(name => name.toLowerCase().includes(query.trim().toLowerCase()));
  const listed = names.includes(settings.model);

  return (
    <fieldset className="run-options">
      <legend>Model settings</legend>
      <label className="full">Provider
        <select value={settings.provider} onChange={e => {
          const provider = e.target.value;
          filter("");
          configure({ ...settings, provider, thinking: false, funding: provider === "ollama" ? "personal" : settings.funding, model: models[provider][0] });
        }}>
          {Object.keys(models).map(name => <option key={name} value={name}>{providerNames[name]}</option>)}
        </select>
      </label>
      {names.length > 12 && <label className="full">Filter models
        <input type="search" value={query} onChange={e => filter(e.target.value)} placeholder={`Search ${names.length} models`} />
      </label>}
      <label className="full">Model
        <select value={settings.model} onChange={e => {
          configure({ ...settings, model: e.target.value });
          filter("");
        }}>
          {!matches.includes(settings.model) && <option disabled value={settings.model}>{settings.model} ({listed ? "current" : "unavailable"})</option>}
          {matches.map(name => <option key={name}>{name}</option>)}
        </select>
      </label>
      <small role="status">{query && `${matches.length} matches · `}{catalogLabel(catalog[settings.provider])}</small>
      {!listed && <small role="alert">Your saved model is no longer listed. Select another to continue.</small>}
      <label>Max output tokens
        <input type="number" min={1} max={4096} value={settings.max_tokens || ""}
          onChange={e => configure({ ...settings, max_tokens: Number(e.target.value) })} />
      </label>
      <label>Temperature
        <input type="number" min={0} max={1} step="any" placeholder="Default" value={settings.temperature ?? ""}
          onChange={e => configure({ ...settings, temperature: e.target.value ? Number(e.target.value) : null })} />
      </label>
      {thinking_providers.includes(settings.provider) && <label className="full share thinking-switch">
        <span>Thinking mode · {settings.thinking ? "On" : "Off"}
          <small>When supported, thinking uses output tokens and is saved in private run history.</small>
        </span>
        <input type="checkbox" role="switch" aria-label="Thinking mode" checked={settings.thinking}
          onChange={e => configure({ ...settings, thinking: e.target.checked })} />
      </label>}
    </fieldset>
  );
}

