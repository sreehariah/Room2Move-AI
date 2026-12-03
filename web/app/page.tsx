"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import BoxOverlay from "@/components/BoxOverlay";
import InventoryPanel from "@/components/InventoryPanel";
import {
  analyzeImage,
  apiHealthy,
  wakeApi,
  validateFile,
  IS_REMOTE_CONFIGURED,
} from "@/lib/api";
import { demoAnalyze, DEMO_IMAGE } from "@/lib/demo";
import type { Inventory } from "@/lib/types";

type Status = "idle" | "loading" | "done" | "error";
// Remote API reachability. Only meaningful when IS_REMOTE_CONFIGURED.
type ApiState = "checking" | "online" | "offline";

export default function Home() {
  const [src, setSrc] = useState<string | null>(null);
  const [inventory, setInventory] = useState<Inventory | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [apiState, setApiState] = useState<ApiState>(
    IS_REMOTE_CONFIGURED ? "checking" : "offline",
  );
  const [waking, setWaking] = useState(false);
  const [wakeMsg, setWakeMsg] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  // One health check on load. Deliberately no interval/keep-alive: a free
  // Render instance should be allowed to sleep so its monthly hours last.
  useEffect(() => {
    if (!IS_REMOTE_CONFIGURED) return;
    let alive = true;
    apiHealthy().then((ok) => alive && setApiState(ok ? "online" : "offline"));
    return () => {
      alive = false;
    };
  }, []);

  const live = IS_REMOTE_CONFIGURED && apiState === "online";

  const runDemo = useCallback(async () => {
    setError(null);
    setSrc(DEMO_IMAGE);
    setStatus("loading");
    setInventory(null);
    const inv = await demoAnalyze();
    setInventory(inv);
    setStatus("done");
  }, []);

  const wake = useCallback(async () => {
    setWaking(true);
    setWakeMsg("Waking the server…");
    const ok = await wakeApi((n, max) =>
      setWakeMsg(`Waking the server… (${n}/${max}, up to ~1 min on first use)`),
    );
    setWaking(false);
    setWakeMsg(null);
    setApiState(ok ? "online" : "offline");
    if (!ok) setError("The server didn't wake in time. Try again in a moment.");
  }, []);

  const handleFile = useCallback(
    async (file: File) => {
      const invalid = validateFile(file);
      if (invalid) {
        setError(invalid);
        return;
      }
      setError(null);
      setSrc(URL.createObjectURL(file));
      setInventory(null);

      if (!IS_REMOTE_CONFIGURED) {
        setStatus("error");
        setError(
          "No live API is configured for this site. Use “Try a sample room” to see the demo.",
        );
        return;
      }

      setStatus("loading");
      try {
        const inv = await analyzeImage(file);
        setInventory(inv);
        setApiState("online");
        setStatus("done");
      } catch (e) {
        setApiState("offline");
        setStatus("error");
        setError(e instanceof Error ? e.message : "Analysis failed.");
      }
    },
    [],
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

  // --- status pill ---
  const pill = !IS_REMOTE_CONFIGURED
    ? { cls: "amber", dot: "bg-amber-400", text: "demo mode" }
    : apiState === "checking"
      ? { cls: "slate", dot: "bg-slate-400", text: "connecting…" }
      : apiState === "online"
        ? { cls: "emerald", dot: "bg-emerald-400", text: "live API" }
        : { cls: "amber", dot: "bg-amber-400", text: "live API · asleep" };

  const pillClasses: Record<string, string> = {
    emerald: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
    amber: "border-amber-400/30 bg-amber-400/10 text-amber-300",
    slate: "border-slate-400/30 bg-slate-400/10 text-slate-300",
  };

  return (
    <main className="mx-auto max-w-6xl px-6 py-10 sm:py-16">
      <header className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-2">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-500 text-lg font-black">
            R2
          </span>
          <span className="text-lg font-semibold tracking-tight">
            Room2Move<span className="text-brand-400">·AI</span>
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${pillClasses[pill.cls]}`}
          >
            <span className={`h-2 w-2 rounded-full ${pill.dot}`} />
            {pill.text}
          </span>
          {IS_REMOTE_CONFIGURED && apiState === "offline" && (
            <button
              onClick={wake}
              disabled={waking}
              className="rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-medium transition-colors hover:bg-white/10 disabled:opacity-50"
            >
              {waking ? "waking…" : "Wake server"}
            </button>
          )}
        </div>
      </header>

      {wakeMsg && (
        <p className="mt-4 text-sm text-amber-300">{wakeMsg}</p>
      )}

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
            <p className="mt-1 text-sm text-slate-500">
              JPG, PNG or WebP, up to 10 MB
            </p>
            {error && <p className="mt-3 text-sm text-amber-300">{error}</p>}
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
              accept="image/png,image/jpeg,image/webp"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleFile(f);
              }}
            />
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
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
                      {IS_REMOTE_CONFIGURED && apiState !== "online" && (
                        <span className="max-w-xs text-center text-xs text-slate-500">
                          First request can take ~1 min while the free server
                          wakes up.
                        </span>
                      )}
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
