import type { Inventory } from "./types";

const DEFAULT_LOCAL = "http://127.0.0.1:8000";
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? DEFAULT_LOCAL;

/** True when a real (non-localhost) API has been configured at build time. */
export const IS_REMOTE_CONFIGURED =
  /^https?:\/\//.test(API_BASE) && !/127\.0\.0\.1|localhost/.test(API_BASE);

// --- client-side upload limits (defence in depth; the API enforces its own) ---
export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024; // 10 MB
export const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];

/**
 * Health-check cooldown. We deliberately never poll on a timer: a free Render
 * instance sleeps after ~15 min idle, and constant pings would keep it awake
 * and exhaust the monthly free hours. Health is checked only on load and on an
 * explicit user action, and results are cached for this window.
 */
const HEALTH_COOLDOWN_MS = 60_000;
let _lastHealth: { at: number; ok: boolean } | null = null;

function fetchWithTimeout(
  url: string,
  init: RequestInit = {},
  timeoutMs = 8000,
): Promise<Response> {
  const ctrl = new AbortController();
  const id = setTimeout(() => ctrl.abort(), timeoutMs);
  return fetch(url, { ...init, signal: ctrl.signal }).finally(() =>
    clearTimeout(id),
  );
}

/** Single, short health check. Cached briefly so repeated calls don't hammer
 *  a sleeping instance. Pass force to bypass the cache (used by wakeApi). */
export async function apiHealthy(force = false): Promise<boolean> {
  if (
    !force &&
    _lastHealth &&
    Date.now() - _lastHealth.at < HEALTH_COOLDOWN_MS
  ) {
    return _lastHealth.ok;
  }
  let ok = false;
  try {
    const res = await fetchWithTimeout(
      `${API_BASE}/health`,
      { cache: "no-store" },
      4000,
    );
    ok = res.ok;
  } catch {
    ok = false;
  }
  _lastHealth = { at: Date.now(), ok };
  return ok;
}

/**
 * Wake a sleeping Render instance: retry health a few times over ~60s,
 * reporting progress. Only ever runs on an explicit user click, so it does
 * not contribute to idle keep-alive traffic.
 */
export async function wakeApi(
  onTick?: (attempt: number, max: number) => void,
  maxAttempts = 12,
  gapMs = 5000,
): Promise<boolean> {
  for (let i = 1; i <= maxAttempts; i++) {
    onTick?.(i, maxAttempts);
    if (await apiHealthy(true)) return true;
    if (i < maxAttempts) await new Promise((r) => setTimeout(r, gapMs));
  }
  return false;
}

export function validateFile(file: File): string | null {
  if (!file.type.startsWith("image/")) return "Please choose an image file.";
  if (ALLOWED_TYPES.length && !ALLOWED_TYPES.includes(file.type))
    return "Unsupported image type. Use JPG, PNG or WebP.";
  if (file.size > MAX_UPLOAD_BYTES)
    return `Image is too large (max ${MAX_UPLOAD_BYTES / 1024 / 1024} MB).`;
  return null;
}

/** POST an image to the API. Long timeout to tolerate a Render cold start. */
export async function analyzeImage(
  file: File,
  referenceLabel?: string,
): Promise<Inventory> {
  const invalid = validateFile(file);
  if (invalid) throw new Error(invalid);

  const form = new FormData();
  form.append("file", file);
  if (referenceLabel) form.append("reference_label", referenceLabel);

  let res: Response;
  try {
    res = await fetchWithTimeout(
      `${API_BASE}/inventory`,
      { method: "POST", body: form },
      90_000, // allow for a cold-started free instance
    );
  } catch {
    throw new Error(
      "Could not reach the analysis API (it may be starting up). Try again in a moment.",
    );
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return (await res.json()) as Inventory;
}
