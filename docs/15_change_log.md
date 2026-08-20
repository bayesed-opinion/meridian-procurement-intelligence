# 15 — Change Log

Running log of production fixes and notable changes made after the initial
build, kept for handoff between contributors (human or AI). **Read this
before touching voice, dashboard-briefing, or Cloud Run deploy config** —
several non-obvious constraints below have already caused real bugs once.

How to use this file:
- New entries go at the **top**, newest first.
- Each entry: what broke (symptom), why (root cause), what changed (files),
  and status (deployed / pending / needs follow-up).
- If you touch a file referenced in an entry below and don't understand why
  it's written the way it is, read the entry first — it's probably there on
  purpose.
- When you make a change worth knowing about later, add an entry. Doesn't
  need to be every commit — bug fixes, infra changes, and anything that
  looks weird out of context are worth logging; routine feature work
  usually isn't.

---

## 2026-08-20 — Collusion Graph 500s in production ("Couldn't load the collusion analysis")

**Reported symptom**: Collusion Graph page reliably (not intermittently,
despite looking that way) failed to load in production, sometimes after a
skeleton flash, sometimes immediately — always ending in the frontend's
generic "Couldn't load the collusion analysis" error. Had worked fine "a
week ago," which in hindsight meant it had only ever been tested against a
locally-run backend, not the deployed one.

**Root cause**: `backend/app/engines/collusion_engine.py` read its bid
dataset from a path computed as `Path(__file__).resolve().parents[3] /
"data" / "generated" / "collusion_bids.json"` — i.e. a `data/` folder living
*above* `backend/`, at the actual repo root. But
`.github/workflows/deploy-backend.yml` builds the Docker image with
`working-directory: ./backend`, so the build context is scoped to
`backend/` only — the top-level `data/` folder was never part of it and
never made it into the image. Every `POST /collusion/analyze` call in
production hit `FileNotFoundError` inside a plain sync `def` endpoint with
no error handling → unhandled 500 → frontend's `.catch(() => setError(true))`
showed the generic error. This engine was the *only* one affected because
it's deliberately designed to read its dataset straight from a JSON file at
request time rather than the DB (see its own module docstring) — every
other engine reads from the already-seeded Postgres DB, which was fine.

**Fix**:
- Copied the dataset into `backend/data/generated/collusion_bids.json` —
  i.e. inside the directory that's actually part of the Docker build
  context.
- `backend/app/engines/collusion_engine.py` — changed the path constant
  from `parents[3]` (repo root) to `parents[2]` (`backend/` itself, which
  is `/app` inside the container after `COPY . .`), renamed `REPO_ROOT` →
  `BACKEND_ROOT` to match, and expanded the module docstring to explain
  why the dataset needs to live inside `backend/` at all. Verified
  end-to-end locally post-fix: `analyze_collusion()` now returns the
  expected 17 vendors / 2 clusters / 9 edges (Cluster A: AlphaBuilders,
  AlphaCon, AlfaWorks; Cluster B: MetalWorks, SteelStar, IronCore,
  AlloyCraft) — matches the AC in `data/synthetic/generate_collusion.py`.
- `data/synthetic/generate_collusion.py` — `main()` now writes the
  generated dataset to **both** `data/generated/collusion_bids.json` (the
  canonical top-level location) **and** `backend/data/generated/collusion_bids.json`
  (the one actually served) on every regeneration, so the two copies can't
  drift apart again. **If you ever regenerate this dataset, both paths get
  written automatically — you don't need to manually copy anything.**

**Status**: fix applied and verified locally (engine runs, correct output).
Not yet committed/pushed — will go out with the other pending fixes in this
log. No Dockerfile or CI workflow changes were needed; the existing build
context already covers `backend/data/` once the file lives there.

**If this pattern bites again**: any engine/script that reads a file via a
`Path(__file__).resolve().parents[N]`-style repo-relative path needs that
target file to actually live inside `backend/`, since that's the only
directory the production Docker build context includes. `parents[3]` from
anything under `backend/app/**/*.py` reaches outside `backend/` and will
silently work locally while 404/500ing in production — this exact bug can
recur anywhere else the same pattern is used. Worth a quick
`grep -rn "parents\[3\]" backend/` sanity check next time something "worked
locally but not in prod."

---

## 2026-08-20 — Production voice/briefing flakiness (Cloud Run cold starts)

**Reported symptoms** (live on `meridian-backend` Cloud Run + Vercel
frontend, ahead of in-person judging):
- Dashboard welcome voice message often silently doesn't play.
- Morning briefing often shows "Audio playback failed. The briefing may
  still be generating — try again in a moment," and when it does play,
  it's the same text every day.
- Mic often returns "No speech detected in audio" or "failed to fetch"
  right after logging in — but "works fine after a while."

**Root cause**: the backend was deployed via `gcloud run deploy` with no
`--min-instances`, no `--no-cpu-throttling`. Combined with two startup-time
bugs, this produced three distinct but related failure modes:

1. **Scale-to-zero cold starts.** Default Cloud Run behavior kills the
   instance when idle. The next request pays for DB connect + `alembic
   upgrade head` + importing torch/faster-whisper/google-genai/pymupdf +
   model load, all before anything responds. This is the literal mechanism
   behind "works after a while" — the first hit after any idle period eats
   the full cold-start cost.
2. **STT preload wasn't actually blocking startup.** `backend/app/voice/stt.py`
   has a module docstring ("COLD-START PITFALL") explicitly warning that the
   Whisper model must finish loading before real traffic arrives, or
   requests racing the load "cascade into several consecutive requests
   silently returning empty transcripts." But `main.py`'s startup handler
   called `preload_model()` via `asyncio.create_task(...)` — fire-and-forget,
   not awaited — so Cloud Run marked the instance ready before the model
   was actually warm. Every cold start reproduced the exact bug the
   docstring warned about.
3. **Background dashboard-briefing refresh could get starved.** Without
   `--no-cpu-throttling`, Cloud Run only allocates CPU while a request is
   in flight. `main.py`'s dashboard pre-warm and `dashboard.py`'s
   stale-cache background refresh (`asyncio.create_task(_background_refresh())`)
   both run detached from any request — meaning they could get frozen
   mid-Gemini-call/mid-TTS the instant the instance went idle, before ever
   completing. Net effect: the cached briefing (and its `audio_url`) never
   actually updated, so it kept serving the same old/fallback text, and
   `audio_url` frequently stayed `null` → the frontend's "still generating"
   error.

A fourth, related-but-secondary issue: generated audio (welcome message,
briefing, mic responses) is written to **local container disk**
(`AUDIO_RESPONSE_DIR` / `AUDIO_OUTPUT_DIR`), then served by a *second*
request to a `GET .../audio/{filename}` route. Local disk is per-instance
and ephemeral on Cloud Run — if that second request lands on a different
instance than the one that wrote the file, it 404s. This wasn't the primary
cause (the service rarely scaled past 1 instance in testing) but was a
latent bug waiting to happen under any real concurrent load.

**Fix**:
- `backend/app/main.py` — `await preload_model()` instead of
  `asyncio.create_task(preload_model())`. Startup now blocks ~6s until STT
  is genuinely warm before Cloud Run gets marked ready. (Dashboard pre-warm
  intentionally stays as a background task — awaiting it would add 2-3 min
  to every deploy — it's fixed by the CPU-throttling flag below instead.)
- `.github/workflows/deploy-backend.yml` — added
  `--min-instances 1 --max-instances 1 --no-cpu-throttling` to the
  `gcloud run deploy` command.
  - `--min-instances 1` removes scale-to-zero entirely — no more cold
    starts during a live demo.
  - `--max-instances 1` pins all traffic to a single instance, which as a
    side effect fully resolves the local-disk cross-instance 404 issue
    without needing a GCS migration under time pressure. **This is a
    deliberate scope trade-off for the hackathon deployment** — fine for
    demo-level concurrency (single Cloud Run instance, 2 vCPU / 4Gi, judge
    traffic), but if this app ever needs to serve real concurrent load,
    the audio files need to move to GCS (or another shared store) and this
    max-instances pin should come back off. Don't "clean this up" by
    removing `--max-instances 1` without doing that migration first.
  - `--no-cpu-throttling` ensures the background briefing-refresh task
    actually gets CPU time and can complete.
- `frontend/src/pages/Dashboard.tsx` — added an `onerror` handler to the
  welcome-audio `Audio` object (previously had `onplay`/`onended`/`onpause`
  but no `onerror`, so a failed load/404 failed completely silently with
  no console trace). Logging-only, no UI change — defensive, shouldn't fire
  in practice now that `--max-instances 1` removes the 404 cause.

**Status**: fix applied on `dev`, will be committed and pushed to `master`
(the branch `deploy-backend.yml` deploys from) — check the Actions tab or
`gcloud run services describe meridian-backend` to confirm the new revision
picked up the flags before relying on this for a live demo.

**Known follow-up, not urgent**: audio storage is still local-disk-based.
If this app grows past a single Cloud Run instance, move
`AUDIO_RESPONSE_DIR`/`AUDIO_OUTPUT_DIR` writes to a GCS bucket and serve
signed/public URLs instead of `FileResponse` from local disk — that's the
real fix for cross-instance audio serving; pinning `--max-instances 1` is
a stopgap, not the permanent answer.
