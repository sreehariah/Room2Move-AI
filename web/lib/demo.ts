import type { Inventory } from "./types";

/**
 * A plausible result used when the backend is not running, so the UI is
 * presentable on its own. Boxes are in the coordinate space of the bundled
 * demo image (1600x1067).
 */
// Prefix the public asset with the base path so it resolves when the site is
// served from a GitHub Pages sub-path.
const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
export const DEMO_IMAGE = `${BASE}/demo-room.svg`;
export const DEMO_IMAGE_SIZE = { width: 1600, height: 1067 };

export const DEMO_INVENTORY: Inventory = {
  items: [
    { label: "couch", confidence: 0.94, volume_m3: 1.5, needs_disassembly: false, box: [120, 470, 760, 900] },
    { label: "dining table", confidence: 0.88, volume_m3: 0.8, needs_disassembly: true, box: [980, 560, 1480, 860] },
    { label: "chair", confidence: 0.82, volume_m3: 0.3, needs_disassembly: false, box: [860, 520, 1040, 880] },
    { label: "chair", confidence: 0.79, volume_m3: 0.3, needs_disassembly: false, box: [1420, 540, 1580, 870] },
    { label: "tv", confidence: 0.9, volume_m3: 0.15, needs_disassembly: false, box: [300, 170, 640, 400] },
    { label: "potted plant", confidence: 0.71, volume_m3: 0.1, needs_disassembly: false, box: [40, 250, 180, 620] },
  ],
  total_volume_m3: 3.15,
  item_count: 6,
  disassembly_count: 1,
};

/** Fake latency so the demo shows the loading state. */
export function demoAnalyze(): Promise<Inventory> {
  return new Promise((resolve) =>
    setTimeout(() => resolve(DEMO_INVENTORY), 900),
  );
}
