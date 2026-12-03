import type { Inventory } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

/** POST an image to the FastAPI backend and get an inventory back. */
export async function analyzeImage(
  file: File,
  referenceLabel?: string,
): Promise<Inventory> {
  const form = new FormData();
  form.append("file", file);
  if (referenceLabel) form.append("reference_label", referenceLabel);

  const res = await fetch(`${API_BASE}/inventory`, {
    method: "POST",
    body: form,
  });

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

export async function apiHealthy(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}
