# Running & deploying Room2Move-AI

Two parts to run: the **API** (FastAPI + YOLO, Python) and the **web** app
(Next.js). This guide covers running both in Docker locally, then hosting
them free and connecting GitHub for live deploys.

---

## Run locally with Docker (one command)

```bash
docker compose up --build
```

- Frontend → **http://localhost:3000**
- API docs → **http://localhost:8000/docs**

The frontend calls the API at `http://localhost:8000` (set via the
`NEXT_PUBLIC_API_BASE` build arg in [`docker-compose.yml`](../docker-compose.yml)).

**Heads up on the API image:** it installs `torch` + `ultralytics`, so the
first build pulls a few GB and the first `/inventory` request downloads YOLO
weights (cached in the `yolo-weights` volume afterwards). The frontend alone
works in **demo mode** with no API.

Stop with `Ctrl-C`, or `docker compose down` (add `-v` to drop the weights
volume).

### Run a single service

```bash
docker compose up --build web     # frontend only (demo mode)
docker compose up --build api     # API only; test with curl / Swagger
```

---

## Deploy on GitHub (Pages)

GitHub can host the **frontend** for free via GitHub Pages — but **not** the
Python/YOLO API (Pages serves static files only; Actions can't run a
long-lived server). The published site runs in **demo mode**, and can call a
live API hosted elsewhere if you give it a URL.

A workflow is already included at
[`.github/workflows/pages.yml`](../.github/workflows/pages.yml). To turn it
on:

1. Push the repo to GitHub.
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. Push to `main` (or run the workflow manually). It builds a static export
   of `web/` and publishes it to `https://<user>.github.io/<repo>/`.

The workflow derives the Pages sub-path from the repo name automatically, so
assets and the demo image resolve correctly.

**Custom domain:** a project site is served under the account's domain at the
repo path. For this account (user site on `sreehariah.com`) the live demo is:

```
https://sreehariah.com/Room2Move-AI/
```

The sub-path is still `/Room2Move-AI`, so no config change is needed.

**Optional — make it call a live API:** add a repository *variable*
(Settings → Secrets and variables → Actions → **Variables**)
`NEXT_PUBLIC_API_BASE = https://<your-space>.hf.space`, then re-run the
workflow. Also set `ROOM2MOVE_CORS_ORIGINS` on the API to the **origin the
browser sees** — with a custom domain that is `https://sreehariah.com` (not
the `github.io` URL). Without this, the site stays in demo mode.

> Pages is the quickest GitHub-only route to a live, clickable demo. For live
> analysis you still host the API on a Space (below). Vercel is an
> alternative to Pages for the frontend with simpler env-var handling.

## Free hosting

The two pieces have very different needs, so the cheapest reliable setup
hosts them separately:

| Piece | Best free host | Why |
|-------|----------------|-----|
| **Web (Next.js)** | **Vercel** | Native Next.js, GitHub auto-deploy, generous free tier. |
| **API (torch + YOLO)** | **Hugging Face Spaces (Docker)** | Free CPU tier has ~16 GB RAM — enough for torch; most other free tiers (512 MB) OOM. |

> **Lowest-friction option:** deploy only the **frontend to Vercel** and
> leave it in demo mode. It's a complete, clickable showcase with zero
> backend. Add the API later when you want live analysis.

### A. Frontend on Vercel (GitHub-connected)

1. Push this repo to GitHub.
2. On [vercel.com](https://vercel.com) → **Add New → Project** → import the
   repo.
3. Set **Root Directory** to `web`. Vercel auto-detects Next.js.
4. Add an environment variable (once the API is deployed):
   `NEXT_PUBLIC_API_BASE = https://<your-space>.hf.space`
   Leave it unset to ship demo mode.
5. **Deploy.** Every push to `main` now redeploys automatically.

### B. API on Hugging Face Spaces (Docker)

Spaces are git repos that build your `Dockerfile` and give you a public
`https://<user>-<space>.hf.space` URL, free on CPU.

**The Space must be a _Docker_ Space, not Static.** A Static Space only serves
`index.html` and cannot run the API. If you created a Static one, pushing the
backend with the Docker README (below) converts it; if that doesn't take,
delete it and create a new Space choosing **SDK: Docker**.

**Generate a write token first:**

1. Go to **<https://huggingface.co/settings/tokens>**.
2. **Create new token** → Type **Write** (or Fine-grained with write access to
   your Spaces) → name it (e.g. `room2move-deploy`) → **Create** → copy it.
   You only see it once; keep it secret.

**Deploy with the helper script** (converts/creates the Space and pushes the
backend — `Dockerfile`, `pyproject.toml`, `src/`, `configs/`, and a README
with `sdk: docker` + `app_port: 8000`):

```bash
pip install -U huggingface_hub
hf auth login                    # paste the Write token when prompted
# (older huggingface_hub versions: `huggingface-cli login`)
scripts/deploy-hf-space.sh <your-hf-user>/<space-name>
```

For this account:

```bash
scripts/deploy-hf-space.sh sreehariah1/Room2Move-AI
# API live at:  https://sreehariah1-room2move-ai.hf.space
# docs:         https://sreehariah1-room2move-ai.hf.space/docs
```

The first build is a few GB (torch) and takes several minutes; watch the
**Logs** tab on the Space. Then allow the frontend to call it — Space
**Settings → Variables**:

```
ROOM2MOVE_CORS_ORIGINS = https://sreehariah.com
```

Finally point the frontend at the Space (GitHub repo → Settings → Secrets and
variables → Actions → **Variables**):

```
NEXT_PUBLIC_API_BASE = https://sreehariah1-room2move-ai.hf.space
```

and re-run the **Pages** (or Vercel) build so the URL is baked in.

**Keeping the Space in sync with GitHub:** add a GitHub Action that pushes to
the Space on every commit (Hugging Face documents the
`git push` + `HF_TOKEN` secret pattern), or develop in the Space repo
directly. A Space is just git.

### C. API on a free 512 MB host — ONNX image (Render / Koyeb / Fly)

The API ships a **torch-free ONNX image** ([`Dockerfile.onnx`](../Dockerfile.onnx),
bundled `models/yolov8n.onnx`, ~300–400 MB RAM at runtime) that fits a free
512 MB instance. The same image works on Render, Koyeb or Fly.

**Render (recommended — free, no credit card):**

1. Push the repo to GitHub (the model is committed under `models/`).
2. On [render.com](https://render.com) → **New → Web Service** → connect the
   repo.
3. **Runtime: Docker**, **Dockerfile Path: `Dockerfile.onnx`**.
4. **Instance Type: Free.** Render detects the port from `$PORT`
   automatically (the image honours it).
5. Environment variable: `ROOM2MOVE_CORS_ORIGINS = https://sreehariah.com`.
6. Create. You get a URL like `https://<name>.onrender.com`.

> **Free Render services sleep after ~15 min idle.** The frontend is built
> for this: it does a **single** health check on load (no keep-alive polling —
> that would hold the instance awake and burn the monthly free hours), shows a
> `live API · asleep` badge with a **Wake server** button, and when you upload
> a photo it waits up to ~1 min for the cold start. So the free tier isn't
> exhausted by the demo just sitting open. See
> [SECURITY.md](SECURITY.md) for the frontend hardening that ships with it.

Then point the frontend at it — GitHub repo → Settings → Secrets and
variables → Actions → **Variables**:

```
NEXT_PUBLIC_API_BASE = https://<name>.onrender.com
```

and re-run the **Pages** workflow.

> **Koyeb** works the same way (Create Service → GitHub → Dockerfile path
> `Dockerfile.onnx` → Free nano → port 8000), but Koyeb is mid-acquisition by
> Mistral and its free tier/dashboard are in flux — prefer Render for now.
> `docker compose up` also uses this image locally.

### Other hosts (trade-offs)

- **Render** — clean GitHub integration and a `render.yaml` blueprint, but the
  free web service is 512 MB RAM; the torch API will likely OOM. Fine for the
  **frontend** (as a Node service) or an API that drops torch.
- **Railway / Fly.io** — both run the Docker stack well and connect to GitHub,
  but their free allowances are trial credits / require a card, not an
  always-free tier.

---

## Deploying without Docker

- **API:** any Python host — `pip install ".[full]"` then
  `uvicorn room2move.api.main:app --host 0.0.0.0 --port $PORT`.
- **Web:** `cd web && npm ci && npm run build && npm start`.

## Environment variables

| Service | Variable | Purpose |
|---------|----------|---------|
| API | `PORT` | Port to listen on (default 8000; set by most hosts). |
| API | `ROOM2MOVE_CORS_ORIGINS` | Comma-separated allowed origins (your frontend URL). |
| API | `ROOM2MOVE_WEIGHTS` | Path to YOLO weights (default `yolov8n.pt`). |
| API | `ROOM2MOVE_STRATEGY` | `catalog` (default) or `scaled`. |
| Web | `NEXT_PUBLIC_API_BASE` | API base URL, inlined at **build** time. |
