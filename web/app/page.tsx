"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import BoxOverlay from "@/components/BoxOverlay";
import InventoryPanel from "@/components/InventoryPanel";
import { analyzeImage, apiHealthy } from "@/lib/api";
import { demoAnalyze, DEMO_IMAGE } from "@/lib/demo";
import type { Inventory } from "@/lib/types";

type Status = "idle" | "loading" | "done" | "error";

export default function Home() {
  const [src, setSrc] = useState<string | null>(null);
  const [inventory, setInventory] = useState<Inventory | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [live, setLive] = useState<boolean | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    apiHealthy().then(setLive);
  }, []);

  const runDemo = useCallback(async () => {
    setError(null);
    setSrc(DEMO_IMAGE);
    setStatus("loading");
    setInventory(null);
    const inv = await demoAnalyze();
    setInventory(inv);
    setStatus("done");
  }, []);

  const handleFile = useCallback(
    async (file: File) => {
      if (!file.type.startsWith("image/")) {
        setError("Please choose an image file.");
        return;
      }
      setError(null);
      setSrc(URL.createObjectURL(file));
      setInventory(null);

      if (!live) {
        setStatus("error");
        setError(
          "The analysis API isn’t running. Start it with `uvicorn room2move.api.main:app` — or try the demo below.",
        );
        return;
      }
      setStatus("loading");
      try {
        setInventory(await analyzeImage(file));
        setStatus("done");
      } catch (e) {
        setStatus("error");
        setError(e instanceof Error ? e.message : "Analysis failed.");
      }
    },
    [live],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files?.[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  const reset = () => {
    setSrc(null);
    setInventory(null);
    setStatus("idle");
    setError(null);
  };

  return (
    <main className="mx-auto max-w-6xl px-6 py-10 sm:py-16">
      {/* Header */}
      <header className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500 text-lg font-black">
              R2
            </span>
            <span className="text-lg font-semibold tracking-tight">
              Room2Move<span className="text-brand-400">·AI</span>
            </span>
          </div>
        </div>
        <span
          className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
            live
              ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-300"
              : "border-amber-400/30 bg-amber-400/10 text-amber-300"
          }`}
        >
          <span
            className={`h-2 w-2 rounded-full ${live ? "bg-emerald-400" : "bg-amber-400"}`}
          />
          {live === null ? "connecting…" : live ? "API connected" : "demo mode"}
        </span>
      </header>

      {/* Hero */}
      <section className="mt-10 max-w-2xl animate-fade-up">
        <h1 className="text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
          A moving quote from a single{" "}
          <span className="bg-gradient-to-r from-brand-400 to-indigo-300 bg-clip-text text-transparent">
            room photo
          </span>
          .
        </h1>
        <p className="mt-4 text-lg text-slate-400">
          Drop in a photo of a room and Room2Move detects every item, estimates
          its volume in cubic metres, and flags what needs dismantling — in
          seconds.
        </p>
      </section>

      {/* Workspace */}
      <section className="mt-10">
        {!src ? (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => fileInput.current?.click()}
            className={`group flex cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed px-6 py-20 text-center transition-all ${
              dragging
                ? "border-brand-400 bg-brand-500/10"
                : "border-white/15 bg-white/[0.02] hover:border-white/30 hover:bg-white/[0.04]"
            }`}
          >
            <div className="grid h-16 w-16 place-items-center rounded-2xl bg-white/5 text-3xl transition-transform group-hover:scale-110">
              📷
            </div>
            <p className="mt-5 text-lg font-medium">
              Drag a room photo here, or{" "}
              <span className="text-brand-400">browse</span>
            </p>
            <p className="mt-1 text-sm text-slate-500">JPG or PNG, up to 25 MB</p>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                runDemo();
              }}
              className="mt-7 rounded-full border border-white/15 bg-white/5 px-5 py-2 text-sm font-medium transition-colors hover:bg-white/10"
            >
              ✨ Try it with a sample room
            </button>
            <input
              ref={fileInput}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
            {/* Image + boxes */}
            <div className="rounded-3xl border border-white/10 bg-white/[0.02] p-3">
              <div className="relative">
                {inventory ? (
                  <BoxOverlay
                    src={src}
                    items={inventory.items}
                    activeIndex={active}
                    onHover={setActive}
                  />
                ) : (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={src} alt="Room" className="w-full rounded-2xl" />
                )}
                {status === "loading" && (
                  <div className="shimmer absolute inset-0 grid place-items-center rounded-2xl bg-ink/60 backdrop-blur-sm">
                    <div className="flex flex-col items-center gap-3">
                      <div className="h-9 w-9 animate-spin rounded-full border-2 border-white/20 border-t-brand-400" />
                      <span className="text-sm text-slate-300">
                        Detecting items…
                      </span>
                    </div>
                  </div>
                )}
              </div>
              <div className="mt-3 flex justify-between px-1">
                <button
                  onClick={reset}
                  className="text-sm text-slate-400 transition-colors hover:text-white"
                >
                  ← New photo
                </button>
                {inventory && (
                  <span className="text-sm text-slate-500">
                    {inventory.item_count} items detected
                  </span>
                )}
              </div>
            </div>

            {/* Panel */}
            <div className="rounded-3xl border border-white/10 bg-white/[0.02] p-5">
              {inventory ? (
                <InventoryPanel
                  inventory={inventory}
                  activeIndex={active}
                  onHover={setActive}
                />
              ) : status === "error" ? (
                <div className="flex h-full flex-col items-start justify-center gap-4">
                  <p className="text-sm text-amber-300">{error}</p>
                  <button
                    onClick={runDemo}
                    className="rounded-full bg-brand-500 px-5 py-2 text-sm font-medium transition-colors hover:bg-brand-600"
                  >
                    Try the sample room
                  </button>
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-slate-500">
                  Analysing…
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      <footer className="mt-16 border-t border-white/10 pt-6 text-sm text-slate-500">
        Built on a fine-tunable YOLO detector + OpenCV, served by FastAPI.
        Volumes come from an auditable furniture catalogue — numbers a mover can
        defend to a customer.
      </footer>
    </main>
  );
}
