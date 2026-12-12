type ProviderConfig = {
  provider?: string;
  config?: {
    model?: string;
    api_key?: string;
    [key: string]: unknown;
  };
};

export type EffectiveConfig = {
  llm?: ProviderConfig;
  embedder?: ProviderConfig;
};

// Config key holding the API base URL, per provider. Providers missing here
// have no base URL override, so the dashboard hides the field for them.
const LLM_BASE_URL_KEYS: Record<string, string> = {
  openai: "openai_base_url",
  anthropic: "anthropic_base_url",
};

const EMBEDDER_BASE_URL_KEYS: Record<string, string> = {
  openai: "openai_base_url",
};

export type ProviderKind = "llm" | "embedder";

export const getBaseUrlKey = (
  kind: ProviderKind,
  provider: string,
): string | undefined =>
  (kind === "llm" ? LLM_BASE_URL_KEYS : EMBEDDER_BASE_URL_KEYS)[provider];

export const getBaseUrl = (
  kind: ProviderKind,
  section?: ProviderConfig,
): string => {
  const key = section?.provider && getBaseUrlKey(kind, section.provider);
  const value = key ? section?.config?.[key] : undefined;
  return typeof value === "string" ? value : "";
};

export const getEffectiveConfig = (data: unknown): EffectiveConfig | null => {
  if (!data || typeof data !== "object") {
    return null;
  }

  const record = data as Record<string, unknown>;
  return (
    (record.effective_config as EffectiveConfig) ||
    (record.config as EffectiveConfig) ||
    (record as EffectiveConfig)
  );
};

export const buildProviderConfig = ({
  kind,
  provider,
  model,
  apiKey,
  baseUrl,
}: {
  kind: ProviderKind;
  provider: string;
  model: string;
  apiKey?: string;
  baseUrl?: string;
}) => {
  if (!provider) {
    return undefined;
  }

  const config: Record<string, unknown> = {
    model: model || undefined,
    api_key: apiKey || undefined,
  };

  const baseUrlKey = getBaseUrlKey(kind, provider);
  if (baseUrlKey && baseUrl !== undefined) {
    // null (not undefined) so an emptied field clears a saved override.
    config[baseUrlKey] = baseUrl?.trim() || null;
  }

  return { provider, config };
};
