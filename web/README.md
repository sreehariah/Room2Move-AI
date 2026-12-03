# Room2Move-AI — web frontend

Next.js (App Router) + TypeScript + Tailwind. Drag-and-drop a room photo,
see detection boxes drawn over it, and read an animated inventory panel with
per-item volumes and disassembly badges.

## Run

```bash
npm install
npm run dev          # http://localhost:3000
```

Point it at the API with an env var (defaults to `http://127.0.0.1:8000`):

```bash
echo 'NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000' > .env.local
```

## Demo mode

If the API isn't reachable the header shows **demo mode** and the
“Try it with a sample room” button renders a bundled scene with mock
results — so the UI is presentable on its own, with no backend. When the API
is up, uploading your own photo runs the real pipeline.

## Structure

```
app/page.tsx            upload flow, state, layout
components/BoxOverlay    image + scaled detection boxes
components/InventoryPanel stats + hoverable item list
lib/api.ts              talks to the FastAPI backend
lib/demo.ts             bundled sample result
lib/labels.ts           per-class colours
```
