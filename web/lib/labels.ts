// Stable, accessible colour per label for boxes + chips. Falls back to a
// hashed hue so a newly fine-tuned class still gets a distinct colour.
const PALETTE: Record<string, string> = {
  couch: "#3b6cff",
  bed: "#8b5cf6",
  "dining table": "#f59e0b",
  chair: "#10b981",
  bench: "#14b8a6",
  tv: "#ef4444",
  refrigerator: "#06b6d4",
  oven: "#f97316",
  microwave: "#eab308",
  "potted plant": "#22c55e",
  suitcase: "#a855f7",
};

export function colorFor(label: string): string {
  if (PALETTE[label]) return PALETTE[label];
  let hash = 0;
  for (let i = 0; i < label.length; i++)
    hash = (hash * 31 + label.charCodeAt(i)) % 360;
  return `hsl(${hash} 70% 55%)`;
}
