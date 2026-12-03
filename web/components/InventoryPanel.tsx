"use client";

import type { Inventory } from "@/lib/types";
import { colorFor } from "@/lib/labels";

interface Props {
  inventory: Inventory;
  activeIndex: number | null;
  onHover: (index: number | null) => void;
}

function Stat({ value, label }: { value: string; label: string }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 px-4 py-3">
      <div className="text-2xl font-bold tracking-tight text-white">{value}</div>
      <div className="text-xs uppercase tracking-wide text-slate-400">{label}</div>
    </div>
  );
}

export default function InventoryPanel({ inventory, activeIndex, onHover }: Props) {
  return (
    <div className="flex h-full flex-col">
      <div className="grid grid-cols-3 gap-3">
        <Stat value={`${inventory.total_volume_m3}`} label="m³ total" />
        <Stat value={`${inventory.item_count}`} label="items" />
        <Stat value={`${inventory.disassembly_count}`} label="to dismantle" />
      </div>

      <div className="mt-5 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
          Inventory
        </h3>
        <span className="text-xs text-slate-500">hover to locate</span>
      </div>

      <ul className="scroll-slim mt-3 flex-1 space-y-2 overflow-y-auto pr-1">
        {inventory.items.map((it, i) => {
          const active = activeIndex === i;
          const color = colorFor(it.label);
          return (
            <li
              key={i}
              onMouseEnter={() => onHover(i)}
              onMouseLeave={() => onHover(null)}
              className={`flex animate-fade-up items-center gap-3 rounded-xl border px-3 py-2.5 transition-all ${
                active
                  ? "border-white/20 bg-white/10"
                  : "border-white/5 bg-white/[0.03] hover:bg-white/[0.06]"
              }`}
              style={{ animationDelay: `${i * 50}ms` }}
            >
              <span
                className="h-8 w-1.5 shrink-0 rounded-full"
                style={{ backgroundColor: color }}
              />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="truncate font-medium capitalize text-white">
                    {it.label}
                  </span>
                  {it.needs_disassembly && (
                    <span className="rounded-full bg-amber-400/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-300">
                      dismantle
                    </span>
                  )}
                </div>
                <div className="text-xs text-slate-400">
                  {(it.confidence * 100).toFixed(0)}% confidence
                </div>
              </div>
              <div className="shrink-0 text-right">
                <div className="font-semibold tabular-nums text-white">
                  {it.volume_m3}
                </div>
                <div className="text-[10px] uppercase text-slate-500">m³</div>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
