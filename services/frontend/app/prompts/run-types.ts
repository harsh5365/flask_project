export type Settings = {
  provider: string;
  model: string;
  max_tokens: number;
  temperature: number | null;
};

export type Options = {
  keys: Record<string, string>;
  key_storage: boolean;
  settings: Settings;
  models: Record<string, string[]>;
};

export type Run = {
  id: string;
  prompt_id: string;
  version: number;
  inputs: Record<string, string>;
  settings: Settings;
  status: "queued" | "running" | "cancelled" | "completed" | "failed";
  output: string;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  duration_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_usd: number | null;
};
