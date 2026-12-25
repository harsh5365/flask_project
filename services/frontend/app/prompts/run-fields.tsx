import type { Options, Settings } from "./run-types";

export const providerNames: Record<string, string> = {
  gemini: "Google Gemini", openrouter: "OpenRouter", qwen: "Qwen", deepseek: "DeepSeek", zai: "Z.ai",
  ollama: "Ollama (local)", openai: "OpenAI", anthropic: "Anthropic",
};

export function valid(settings: Settings) {
  return Number.isInteger(settings.max_tokens) && settings.max_tokens >= 1 && settings.max_tokens <= 4096 &&
    (settings.temperature === null || (settings.temperature >= 0 && settings.temperature <= 1));
}

export function RunFields({ settings, models, configure }: Pick<Options, "settings" | "models"> & { configure: (value: Settings) => void }) {
  return (
    <div className="run-options">
      <label>Provider
        <select value={settings.provider} onChange={e => {
          const provider = e.target.value;
          configure({ ...settings, provider, funding: provider === "ollama" ? "personal" : settings.funding, model: models[provider][0] });
        }}>
          {Object.keys(models).map(name => <option key={name} value={name}>{providerNames[name]}</option>)}
        </select>
      </label>
      <label>Model
        <select value={settings.model} onChange={e => configure({ ...settings, model: e.target.value })}>
          {models[settings.provider].map(name => <option key={name}>{name}</option>)}
        </select>
      </label>
      <label>Max output tokens
        <input type="number" min={1} max={4096} value={settings.max_tokens || ""}
          onChange={e => configure({ ...settings, max_tokens: Number(e.target.value) })} />
      </label>
      <label>Temperature
        <input type="number" min={0} max={1} step="any" placeholder="Default" value={settings.temperature ?? ""}
          onChange={e => configure({ ...settings, temperature: e.target.value ? Number(e.target.value) : null })} />
      </label>
    </div>
  );
}

