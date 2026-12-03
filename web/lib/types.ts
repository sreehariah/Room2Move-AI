export interface InventoryItem {
  label: string;
  confidence: number;
  volume_m3: number;
  needs_disassembly: boolean;
  box: [number, number, number, number]; // x1, y1, x2, y2 in image pixels
}

export interface Inventory {
  items: InventoryItem[];
  total_volume_m3: number;
  item_count: number;
  disassembly_count: number;
}
