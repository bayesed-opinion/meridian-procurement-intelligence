# Meridian — Execution Plan (Part 3/3)
## Rehearsal Schedule · Cut-Line Triggers · Flagged for Reconsideration

---

## 3. DEMO REHEARSAL SCHEDULE (Week 3, Days 11–17)

| Day | Focus | Details |
|-----|-------|---------|
| **Day 11 (Mon)** | New features | Negotiation simulator pipeline + dashboard briefing. Integration, not polish. |
| **Day 12 (Tue)** | New features | Negotiation sim UI, collusion engine (if not cut), audit trail screen. |
| **Day 13 (Wed)** | New features + cache | Complete remaining features. Begin `demo_reset.py`. Pre-cache demo outputs. |
| **Day 14 (Thu)** | Demo assembly | Wire full storyboard end-to-end. First untimed walkthrough. Fix blocking bugs. `demo_reset.py` finalized. |
| **Day 15 (Fri)** | Hardening | Fix all reliability issues from Day 14 walkthrough. Cross-screen polish. Voice UX polish. Deploy to production target. |
| **Day 16 (Sat)** | Rehearsal Day 1 | Timed run-throughs + failure injection (see below). |
| **Day 17 (Sun)** | Rehearsal Day 2 | Final rehearsals + contingency preparation. |

### What "Rehearsal" Concretely Consists Of

**Day 16 — Rehearsal Day 1 (structured, ~6 hours):**

1. **Timed run-through #1** (morning)
   - Run `demo_reset.py` → execute full 2-min storyboard
   - One person operates, one observes with a stopwatch + notes
   - Log time per segment: Hook (0–15s), Contract Risk (15–35s), Ghost PO (35–60s), Vendor Counterfactual (60–90s), Negotiation Sim (90–115s), Close (115–120s)
   - Note any segment exceeding its budget by >5 seconds

2. **Failure injection round** (mid-morning)
   - Test 1: Kill LLM API mid-demo → verify graceful degradation on each screen
   - Test 2: Simulate network drop during voice query → verify offline fallback or error handling
   - Test 3: Slow database query → verify no UI hang
   - Test 4: Audio playback failure → verify visual-only fallback
   - Fix any hard crashes discovered

3. **Timed run-through #2** (afternoon)
   - Post-fix run — verify fixes didn't break the happy path
   - Focus on transitions between screens (are they smooth or jarring?)
   - Test the "judge drags the slider" moment — is it responsive on deployed environment?

4. **Edge case testing** (late afternoon)
   - Judge asks a voice question not in the scripted set — does it respond sensibly or crash?
   - What happens if someone uploads a contract during the demo? (Should be non-disruptive)
   - Dashboard briefing plays while judge is still talking — is mute obvious and instant?

**Day 17 — Rehearsal Day 2 (final, ~4 hours):**

1. **Fresh-environment validation**
   - `demo_reset.py` on a clean database → full demo → confirm everything works from scratch
   - Run on actual deployment URL (not localhost)

2. **Timed run-through #3** (the "dress rehearsal")
   - Full storyboard, spoken narration included, timed
   - This run must complete without any failures — if it doesn't, there are bugs to fix before judging

3. **Contingency dry-run**
   - Practice the "venue WiFi fails" scenario: switch to faster-whisper, run voice segments
   - Practice the "LLM is slow" scenario: rely on pre-cached responses, skip live Q&A
   - Identify the 60-second version of the demo (if time is cut short, what do you show?)

4. **Final cache validation**
   - Verify all pre-cached audio files play correctly
   - Verify briefing text matches current data
   - Verify negotiation sim contradiction fires reliably (run 3 times)

---

## 4. CUT-LINE TRIGGERS

For each Should-Build and Stretch-Goal feature, a specific calendar checkpoint:

| Feature | Classification | Cut-line trigger |
|---------|---------------|-----------------|
| **Negotiation Simulator** | Should Build | If STT → statement extraction → contradiction detection is not producing correct results on the scripted audio by **end of Day 12**, cut it. Fallback: pre-recorded video of the interaction, shown as a "here's what this looks like" clip rather than live. |
| **Voice Ghost PO Briefing + Vendor Voice Q&A** | Should Build | If `/voice/query` doesn't correctly route and respond to PO and vendor context queries by **end of Day 11**, cut these contexts. Fallback: voice works only on dashboard and contract contexts (which are P0). |
| **Vendor Collusion Detection** | Stretch Goal | If Louvain clustering + signal scoring is not producing 2 clean clusters on the synthetic dataset by **end of Day 10**, cut it entirely. Do not start the D3 graph UI until the engine works. |
| **Collusion Graph UI (D3)** | Stretch Goal | If the collusion engine is cut (per above), this is automatically cut. If the engine works but the D3 graph isn't rendering correctly by **end of Day 13**, cut it. Fallback: show collusion results as a table, not a graph. |
| **General hands-free dashboard voice mode** | Stretch Goal | If the core voice pipeline (T-210 through T-213) isn't stable by **end of Day 10**, do not attempt general voice mode. The scripted demo paths are sufficient. Cut trigger: **end of Day 13** — if it's not working naturally, cut it. |
| **Offline fallback (faster-whisper)** | Insurance | If not integrated by **end of Day 15**, accept the risk and rely on venue WiFi. Don't let this block hardening. |

### Cut decision protocol
When a cut-line trigger is hit:
1. Remove the feature from the demo storyboard immediately
2. Update `demo_reset.py` to skip seeding data for that feature
3. If UI screens were partially built, either hide the navigation link or repurpose as a "coming soon" placeholder
4. Reallocate remaining time to hardening and rehearsal — **never** to starting a different stretch feature

---

## 5. FLAGGED FOR RECONSIDERATION

These are observations about the blueprint that may warrant discussion. **None of these change the plan above** — they're noted separately as the prompt requested.

### 5.1 Auth complexity vs. hackathon timeline
The blueprint specifies "Simple JWT, single-tenant for hackathon (multi-tenant schema, single-tenant enforcement)." For a hackathon demo, even simple JWT may be overhead that doesn't contribute to the demo experience. **Consider:** a hardcoded demo user session with no auth screen, saving 2–3 hours. The multi-tenant schema design (tenant_id columns, etc.) can exist in the schema without building the auth flow.

### 5.2 Gemini native audio as secondary STT path
The blueprint lists Gemini native audio as a "secondary path for conversational voice." Building two STT paths increases integration surface. **Consider:** using Google Cloud STT as the only STT path, and reserving Gemini native audio as a stretch optimization if Google STT's latency proves problematic. Don't build both unless the primary path has a proven issue.

### 5.3 Collusion Engine's demo value vs. build cost
The collusion engine + D3 graph is ~11 hours of work (T-305 + T-306) for a feature classified as Stretch Goal. Its demo slot is zero seconds in the 2-minute storyboard (Part 10). **Consider:** whether those 11 hours would produce more demo impact if redirected to polishing the negotiation simulator (the "clip judges rewatch") or voice interaction quality.

### 5.4 `vendor_scores.cited_clause_id` requires careful orchestration
The FK from `vendor_scores` to `clauses` is what enables the counterfactual engine to cite specific contract clauses. This join only works if vendor scoring runs *after* contract analysis for the same vendor, and if the scoring prompt is designed to reference specific clauses. This isn't just a backend task — the prompt engineering (T-203) must explicitly retrieve and cite clauses, or this field will be silently null. **Flagging** because it's easy to miss in isolated development.

### 5.5 Day count assumption
The plan assumes 17 working days across 3 weeks (5+5+7, with weekend days in Week 3). If the hackathon deadline falls mid-week or the team doesn't work weekends in Week 3, the schedule compresses. **Verify the exact submission deadline** and adjust Day 15–17 accordingly.

---

## QUICK REFERENCE: PHASE SUMMARY

| Phase | Days | Key Deliverable | Gate |
|-------|------|----------------|------|
| **1a** | 1–3 | Upload PDF → segmented clauses in DB | Clauses correctly segmented for sample contracts |
| **1b** | 4–5 | Upload PDF → full risk report in UI | End-to-end pipeline works on live upload, not just seed data |
| **2a** | 6–8 | Ghost PO + Vendor engines read from shared risk_signals | Part 4 join chain demonstrable with real data |
| **2b** | 9–10 | Counterfactual slider + voice queries work | Interactive slider + voice Q&A on contract/dashboard |
| **3a** | 11–14 | All demo features built, demo_reset.py works | Full storyboard walkable end-to-end |
| **3b** | 15–17 | Hardened, rehearsed, deployed | 3 clean timed run-throughs on production |
