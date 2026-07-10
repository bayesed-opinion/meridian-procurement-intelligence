# Meridian — Voice Experience Design
## Engineering Handbook · Part 9

---

## Architecture Summary

One endpoint (`/voice/query`), one assistant, five contexts. Voice reuses existing engine read paths — it never duplicates reasoning.

```
Audio → STT → Intent Classification → Engine Router → Response Generation → TTS → UI Sync → Audit Log
```

---

## 1. CONVERSATION FLOWS

### 1.1 Dashboard Briefing (Auto-play on load)

**Trigger:** Dashboard mounts → `GET /dashboard` → briefing from cache

**Flow:**
```
1. Dashboard loads
2. Fetch cached briefing (GET /dashboard → briefing_audio_url)
3. Auto-play audio (respect user mute preference in localStorage)
4. Stream transcript as captions below waveform
5. On complete: briefing bar shows full transcript, replay button
```

**Sample briefing:**
> "Good morning. Three purchase orders need attention today. PO-214 has an 82% dispute risk, driven by a delayed-delivery pattern and a payment clause we flagged in the signed contract with BuildCorp."

**STT:** Not needed (pre-generated)
**Intent:** Not needed (pre-generated)
**Tool Selection:** Ghost PO engine read path → top N by risk
**Reasoning:** Template-constrained LLM — fixed sentence structure filled with real data
**Citation Retrieval:** `ghost_po_scores.driving_signals` → linked `risk_signals` → linked `clauses`
**Response Generation:** Template: "N purchase orders need attention. [PO] has [score]% risk, driven by [signal] and [clause reference]."
**TTS:** Pre-synthesized and cached in `demo_cache`
**UI Sync:** No citation highlighting (briefing is ambient, not interactive)
**Audit:** Logged as `action: briefing_played`

---

### 1.2 Contract Review Voice Q&A

**Trigger:** User taps mic on contract report screen

**Sample queries + responses:**

| User says | Intent | Engine | Response |
|-----------|--------|--------|----------|
| "Any risky clauses?" | `find-risk` | Risk engine → high-risk clauses | "This contract has 3 high-risk clauses. The most critical is Clause 4.2, an uncapped liability provision on page 3." |
| "Summarize this contract" | `summarize` | Risk engine → overall summary | "This is a 24-clause vendor agreement. Overall risk score is 72. The primary concerns are uncapped liability, vague delivery terms, and aggressive payment terms." |
| "Explain clause 4.2" | `explain-clause` | Clause lookup by section | "Clause 4.2 states that the vendor assumes unlimited liability for defects. This is high-risk because it exposes you to uncapped financial exposure." |
| "What about the payment terms?" | `explain-clause` | pgvector search ("payment terms") | "Clause 5.1 requires payment within 15 calendar days. This is flagged as medium risk — industry standard is net-30." |

**Full pipeline per query:**
```
1. STT: Google Cloud Speech-to-Text → transcript
   - Stream partial results to frontend (live transcription display)

2. Intent Detection: Gemini 2.5 Flash
   - Input: {transcript, context_type: "contract", context_id: contract_id}
   - Output: {intent: "find-risk", entities: []}
   - Latency: <500ms

3. Tool Selection: Route based on intent
   - find-risk → risk_engine.get_high_risk_clauses(contract_id)
   - summarize → risk_engine.get_summary(contract_id)
   - explain-clause → clause_lookup(contract_id, section) OR pgvector_search(contract_id, query)

4. Reasoning: Engine returns structured data + citations
   - {clauses: [...], citations: [{clause_id, section, page}]}

5. Citation Retrieval: Already embedded in engine response

6. Response Generation: Gemini 2.5 Flash
   - Input: {engine_data, citations, instruction: "Respond in 2-3 sentences, cite clause numbers"}
   - Output: {response_text, cited_entity_ids}

7. TTS: Google Cloud TTS
   - Stream first sentence audio immediately
   - Total response <3 sentences for voice brevity

8. UI Sync:
   - As each clause_id is mentioned → highlight that clause in left panel
   - Timing: highlight triggers when TTS reaches that sentence
   - Implementation: response_text includes markers like [cite:clause_id] that map to highlight triggers

9. Audit Log:
   - Write voice_sessions: {context_type: "contract", transcript, intent, response_text, cited_entities}
   - Write audit_logs: {entity_type: "contract", action: "voice_query_processed"}
```

---

### 1.3 Ghost PO Voice Assistant

**Trigger:** User taps mic on watchlist screen OR asks "what needs attention?" on dashboard

| User says | Intent | Response |
|-----------|--------|----------|
| "What needs attention today?" | `what-needs-attention` | "Three POs need attention. PO-214 is highest risk at 82%, driven by BuildCorp's late delivery rate and a payment clause flagged in their contract." |
| "Tell me about PO-214" | `explain-clause` (entity: PO-214) | "PO-214 is a $45,000 order with BuildCorp, expected delivery July 20. Risk score is 82% — the main drivers are a 34% late delivery rate and an uncapped liability clause in the active contract." |
| "Which vendors are risky?" | `what-needs-attention` (vendor focus) | "BuildCorp has the highest risk profile — 3 flagged POs and 2 high-risk contract clauses. SteelPro has moderate risk due to price volatility." |

**Pipeline:** Same as 1.2, but routes to `ghostpo_engine.get_watchlist()` or `ghostpo_engine.get_po_detail(po_id)`.

---

### 1.4 Vendor Comparison Voice

**Trigger:** User taps mic on vendor comparison screen

| User says | Intent | Response |
|-----------|--------|----------|
| "Why did Vendor B lose?" | `compare-vendors` | "Vendor B scored 6.8 versus Vendor A's 7.4. The gap is driven by contract terms — Vendor B's clause 4.2 has uncapped liability, suppressing their score by 0.4 points." |
| "What would flip the ranking?" | `compare-vendors` (counterfactual) | "Vendor B would outrank Vendor A if their contract terms score improved by 0.4 points — essentially, resolving the uncapped liability clause." |

**UI Sync:** When counterfactual is spoken, the relevant slider pulses to draw attention.

---

### 1.5 Negotiation Simulator Voice

**Trigger:** User clicks "Start Simulation"

```
1. Play scripted vendor audio clip
   - Audio pre-loaded, plays through browser Audio API
   - Waveform animation driven by audio amplitude (AnalyserNode)

2. STT: Vendor audio → transcript
   - Stream transcript word-by-word to UI

3. Statement Extraction: Gemini 2.5 Flash
   - Extract factual claims: [{claim: "30 days", type: "payment_term"}]

4. Semantic Search: pgvector
   - Embed claim text → cosine similarity against contract clauses
   - Return top-3 matching clauses

5. Contradiction Check: Gemini 2.5 Flash
   - Input: {claim, matched_clause}
   - Output: {contradiction: true/false, explanation}
   - Structured yes/no — bounded, fast

6. UI Alert:
   - If contradiction: red alert card slides in (500ms spring animation)
   - Card shows: vendor claim vs. contract clause, with clause citation
   - TTS speaks: "Contradiction detected. The vendor claims 30 days, but Clause 4.2 specifies 15 days."

7. Risk Score Bump:
   - Optionally increment vendor's risk signal (for demo narrative continuity)

8. Audit:
   - voice_sessions: full transcript, claims, contradictions
   - audit_logs: {entity_type: "contract", action: "contradiction_detected", citations}
```

---

### 1.6 Audit Trail Voice

**Trigger:** User taps mic on audit trail screen

| User says | Intent | Response |
|-----------|--------|----------|
| "What happened to this contract today?" | `summarize` (audit context) | "This contract was scored at 10:05 AM with a risk score of 72. Three high-risk clauses were flagged. At 10:10 AM, PO-214 was re-scored based on the new risk signals." |

---

## 2. VOICE UX STATE MACHINE

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Listening : Mic tap
    Listening --> Processing : Silence detected / manual stop
    Listening --> Idle : Mic tap (cancel)
    Processing --> Speaking : Response ready
    Processing --> Error : STT/LLM failure
    Speaking --> Idle : Audio complete
    Speaking --> Listening : Mic tap (interrupt)
    Error --> Idle : Auto-dismiss (3s)
    Error --> Listening : Retry tap

    state Idle {
        [*] --> PulseAnimation
    }
    state Listening {
        [*] --> WaveformActive
        [*] --> StreamTranscript
    }
    state Processing {
        [*] --> ThinkingDots
    }
    state Speaking {
        [*] --> OutputWaveform
        [*] --> CaptionStream
        [*] --> CitationHighlight
    }
```

### State visual specs

| State | Mic appearance | Panel | Duration |
|-------|---------------|-------|----------|
| **Idle** | Indigo circle, subtle pulse ring | Hidden | Indefinite |
| **Listening** | Red circle, waveform responds to input amplitude | Shows "Listening..." + streaming transcript | Until silence (2s) or tap |
| **Processing** | Indigo circle, three-dot animation | Shows transcript + "Thinking..." | 1–4s |
| **Speaking** | Light indigo circle, output waveform | Shows response text streaming + citations | Until audio complete |
| **Error** | Grey circle | Shows error message + retry CTA | 3s auto-dismiss |

---

## 3. IMPLEMENTATION NOTES

### Audio Capture
```javascript
// Use MediaRecorder API
const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
const recorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
recorder.ondataavailable = (e) => audioChunks.push(e.data);
```

### Streaming Responses
- Use SSE (Server-Sent Events) for streaming partial transcript and response text
- TTS audio: first sentence streamed as soon as synthesized

### Interrupt Handling
- Tap mic during Speaking → immediately stop audio playback → transition to Listening
- No "please wait" blocking state — instant interrupt

### Citation Sync
- Response text includes markers: `"Clause 4.2 [cite:uuid] specifies 15 days"`
- Frontend parses markers, maps to highlight timing
- As TTS reaches each sentence, corresponding clause highlights in document viewer

### Caching Strategy
- Dashboard briefing: always cached (regenerated on schedule or manual refresh)
- Negotiation sim: results cached by `(audio_clip_id, contract_id)` pair
- Ad-hoc voice queries: not cached (live LLM, bounded latency acceptable)

### Offline Fallback
- If Google STT unreachable: fall back to faster-whisper (local)
- If Google TTS unreachable: show text-only response (no audio)
- If Gemini unreachable: return "I'm unable to process that right now" + show cached data if available
