export type Settings = {
  provider: string;
  funding: "personal" | "platform";
  model: string;
  max_tokens: number;
  thinking: boolean;
  temperature: number | null;
};

export type Options = {
  keys: Record<string, string>;
  key_storage: boolean;
  balance: number;
  platform_models: string[];
  settings: Settings;
  thinking_providers: string[];
  catalog: Record<string, { source: string; checked_at: string }>;
  models: Record<string, string[]>;
};

export type Run = {
  id: string;
  prompt_id: string;
  version: number;
  inputs: Record<string, string>;
  settings: Settings;
  status: "queued" | "running" | "cancelled" | "completed" | "failed";
  cancel_requested: boolean;
  reserved_credits: number | null;
  charged_credits: number | null;
  refunded_credits: number | null;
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

export type Estimate = {
  usd?: number | null;
  credits?: number;
  balance?: number;
  error?: string | null;
};
