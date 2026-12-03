"use client";

import { useEffect, useRef, useState } from "react";
import type { InventoryItem } from "@/lib/types";
import { colorFor } from "@/lib/labels";

interface Props {
  src: string;
  items: InventoryItem[];
  activeIndex: number | null;
  onHover: (index: number | null) => void;
}

/**
 * Shows the room image with detection boxes overlaid. Boxes are given in the
 * image's natural pixel coordinates, so we scale by the rendered size and
 * keep them aligned on resize.
 */
export default function BoxOverlay({ src, items, activeIndex, onHover }: Props) {
  const imgRef = useRef<HTMLImageElement>(null);
  const [natural, setNatural] = useState({ w: 1, h: 1 });
  const [rendered, setRendered] = useState({ w: 0, h: 0 });

  useEffect(() => {
    const el = imgRef.current;
    if (!el) return;
    const update = () =>
      setRendered({ w: el.clientWidth, h: el.clientHeight });
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, [src]);

  const sx = rendered.w / natural.w;
  const sy = rendered.h / natural.h;

  return (
    <div className="relative inline-block w-full">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        ref={imgRef}
        src={src}
        alt="Uploaded room"
        className="w-full rounded-2xl"
        onLoad={(e) => {
          const el = e.currentTarget;
          setNatural({ w: el.naturalWidth, h: el.naturalHeight });
          setRendered({ w: el.clientWidth, h: el.clientHeight });
        }}
      />
      <div className="pointer-events-none absolute inset-0">
        {items.map((it, i) => {
          const [x1, y1, x2, y2] = it.box;
          const active = activeIndex === null || activeIndex === i;
          const color = colorFor(it.label);
          return (
            <div
              key={i}
              className="pointer-events-auto absolute animate-box-in rounded-md border-2 transition-all duration-200"
              style={{
                left: x1 * sx,
                top: y1 * sy,
                width: (x2 - x1) * sx,
                height: (y2 - y1) * sy,
                borderColor: color,
                boxShadow: active ? `0 0 0 3px ${color}33` : "none",
                opacity: active ? 1 : 0.25,
                animationDelay: `${i * 60}ms`,
              }}
              onMouseEnter={() => onHover(i)}
              onMouseLeave={() => onHover(null)}
            >
              <span
                className="absolute -top-6 left-0 whitespace-nowrap rounded px-1.5 py-0.5 text-[11px] font-semibold text-white"
                style={{ backgroundColor: color }}
              >
                {it.label} · {(it.confidence * 100).toFixed(0)}%
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
