# Meridian — UI/UX Design Specification
## Engineering Handbook · Part 7

---

## Design Philosophy

**Linear/Stripe Dashboard** aesthetic — enterprise-serious, information-dense, not cluttered. Voice is ambient (persistent mic + response panel), never a full-screen chatbot takeover. Data stays visible while voice responds.

---

## 1. DASHBOARD (`/`)

### Purpose
Morning command center — what needs attention today, spoken and shown.

### Layout
```
┌──────────────────────────────────────────────────────────┐
│  ┌─ Nav Sidebar ─┐  ┌─ Main Content ──────────────────┐ │
│  │ Dashboard  ●   │  │ ┌─────────────────────────────┐ │ │
│  │ Contracts      │  │ │  VOICE BRIEFING BAR         │ │ │
│  │ PO Watchlist   │  │ │  ≋≋≋ waveform ≋≋≋  [🔇]    │ │ │
│  │ Vendors        │  │ │  "3 POs need attention..."   │ │ │
│  │ Negotiation    │  │ └─────────────────────────────┘ │ │
│  │ Collusion      │  │                                 │ │
│  │ Audit Trail    │  │ ┌──────┐ ┌──────┐ ┌──────┐    │ │
│  │                │  │ │ 2    │ │ 5    │ │ 1    │    │ │
│  │                │  │ │Pend. │ │Watch │ │Vendor│    │ │
│  │                │  │ │Contrc│ │POs   │ │Decis.│    │ │
│  │                │  │ └──────┘ └──────┘ └──────┘    │ │
│  │                │  │                                 │ │
│  │                │  │ ┌─ Recent Activity ───────────┐ │ │
│  │                │  │ │ • Contract scored (2m ago)   │ │ │
│  │                │  │ │ • PO-214 flagged (1h ago)    │ │ │
│  │                │  │ └─────────────────────────────┘ │ │
│  │           [🎙] │  └─────────────────────────────────┘ │
│  └────────────────┘                                      │
└──────────────────────────────────────────────────────────┘
```

### Components
| Component | Details |
|-----------|---------|
| **Voice Briefing Bar** | Auto-plays on load (mutable). Waveform animation while speaking. Transcript appears as captions below waveform. Fade-in on mount. |
| **Summary Cards (×3)** | Contracts pending review, PO watchlist count, Vendor decisions pending. Each clickable → navigates to relevant screen. Amber/red accent on count if >0. Skeleton loader while data loads. |
| **Recent Activity Feed** | Last 5 `audit_logs` entries. Relative timestamps. Expandable to full reasoning. |
| **Persistent Mic** | Bottom-left of sidebar. Subtle pulse animation when idle. |

### States
| State | Behavior |
|-------|----------|
| **Loading** | Skeleton cards (3 grey rectangles pulsing). Briefing bar shows "Preparing briefing..." |
| **Empty** | "No contracts uploaded yet" with prominent Upload CTA button |
| **Error** | Briefing bar shows "Briefing unavailable" with retry. Cards show "--" for counts |
| **Briefing playing** | Waveform animates, mute button visible, transcript streams word-by-word |

### Micro-interactions
- Cards: subtle scale(1.02) on hover, 150ms ease-out
- Briefing mute: instant toggle, icon transitions from speaker to muted
- Activity items: slide-in from right on initial load, staggered 50ms
- Card count numbers: count-up animation from 0 on mount (300ms)

---

## 2. CONTRACT UPLOAD (`/contracts/upload`)

### Purpose
Upload a contract PDF and watch it being analyzed in real-time.

### Layout
```
┌─────────────────────────────────────────┐
│  Upload Contract                        │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │                                 │   │
│  │     📄 Drag & drop a PDF       │   │
│  │     or click to browse          │   │
│  │                                 │   │
│  │     Accepted: .pdf (max 20MB)   │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ── Processing Pipeline ──              │
│  ● Extracting text ........... ✓       │
│  ● Segmenting clauses ........ ●       │
│  ○ Scoring risk                         │
│  ○ Generating embeddings                │
│                                         │
│  Clause 12/24 scored...                 │
└─────────────────────────────────────────┘
```

### Staged Progress
- 4 stages: Extracting → Segmenting → Scoring → Embedding
- Each stage: unfilled circle (○) → active spinner (●) → green check (✓) → red X on error
- Below scoring stage: "Clause N/M scored..." with per-clause progress
- This is NOT a generic spinner — it's a deliberate "analyst thinking" narrative

### States
| State | Behavior |
|-------|----------|
| **Idle** | Drop zone with dashed border. Hover → border goes solid blue |
| **Dragging** | Drop zone background pulses blue |
| **Uploading** | File name shown, upload progress bar |
| **Processing** | Staged progress indicator animates |
| **Complete** | "Analysis complete ✓" with "View Report →" button |
| **Error** | Red X on failed stage. "Extraction failed — retry?" with button. Clear error message. |

---

## 3. CONTRACT RISK REPORT (`/contracts/:id`)

### Purpose
The core "analyst's findings" screen — clause-by-clause risk breakdown with voice Q&A.

### Layout
```
┌──────────────────────────────────────────────────────┐
│  ┌─ Document Viewer (50%) ─┐ ┌─ Analysis Panel ───┐ │
│  │                          │ │                     │ │
│  │  [Page 3 of 12]          │ │  RISK SCORE: 72    │ │
│  │                          │ │  ████████░░ HIGH    │ │
│  │  ...contract text...     │ │                     │ │
│  │  ┌───────────────────┐   │ │  TOP 3 DRIVERS:    │ │
│  │  │ ██ HIGHLIGHTED ██ │   │ │  1. Uncapped liab. │ │
│  │  │ ██ CLAUSE 4.2  ██ │   │ │  2. Vague delivery │ │
│  │  └───────────────────┘   │ │  3. No termination │ │
│  │  ...more text...         │ │                     │ │
│  │                          │ │  ── All Clauses ──  │ │
│  │                          │ │  ▸ 4.1 Payment [M]  │ │
│  │                          │ │  ▾ 4.2 Liability[H] │ │
│  │                          │ │    "Uncapped liab..."│ │
│  │                          │ │    Risk: explanation │ │
│  │                          │ │  ▸ 4.3 Force Maj[L] │ │
│  └──────────────────────────┘ └─────────────────────┘ │
│                                              [🎙]      │
└──────────────────────────────────────────────────────┘
```

### Key Interactions
| Interaction | Behavior |
|-------------|----------|
| **Click clause in right panel** | Left panel scrolls to that clause, highlights it with risk-tier color |
| **Click highlighted clause in left panel** | Right panel expands that clause's details |
| **Voice: "Any risky clauses?"** | Spoken answer + top 3 high-risk clauses highlight sequentially in left panel |
| **Voice: "Explain clause 4.2"** | Clause 4.2 highlights, explanation spoken aloud |
| **Expand clause** | Smooth accordion animation (200ms). Shows: source text, plain-language explanation, confidence badge, category tag |

### Risk Tier Colors
- **High** → `#EF4444` bg with 10% opacity, solid left border
- **Medium** → `#F59E0B` bg with 10% opacity, solid left border
- **Low** → `#10B981` bg with 10% opacity, solid left border
- **Unscored** → `#6B7280` bg with 10% opacity, dashed left border + "Needs review" tag

### Loading State
- Skeleton rows in clause list, filling in one-by-one as scoring completes
- Overall score area shows skeleton until all clauses scored

---

## 4. GHOST PO WATCHLIST (`/watchlist`)

### Purpose
Ranked list of POs by dispute/delay risk, with driving signals and clause citations.

### Layout
```
┌────────────────────────────────────────────────────┐
│  Ghost PO Watchlist            [Refresh] [Filter ▾]│
│                                                    │
│  ┌─ PO-214 ─ BuildCorp ─ $45,000 ──── 82% ████ ┐│
│  │  Signals:                                     ││
│  │  • Late delivery rate: 34% (vendor history)   ││
│  │  • Clause 4.2: uncapped liability [→ view]    ││
│  │  • Price 22% above category avg               ││
│  └───────────────────────────────────────────────┘│
│  ┌─ PO-189 ─ SteelPro ─ $28,000 ──── 64% ████  ┐│
│  │  ▸ Expand signals                             ││
│  └───────────────────────────────────────────────┘│
│  ┌─ PO-156 ─ ConMat ─ $12,000 ──── 31% ██       ┐│
│  │  ▸ Expand signals                             ││
│  └───────────────────────────────────────────────┘│
└────────────────────────────────────────────────────┘
```

### Components
| Component | Details |
|-----------|---------|
| **Risk bar** | Horizontal fill bar (0-100%), color transitions: green→amber→red |
| **Signal list** | Expandable per PO. Each signal shows source type icon + description |
| **Clause citation link** | `[→ view]` navigates to contract report with clause highlighted |
| **Sort controls** | Sort by risk score (default desc), vendor, value, date |
| **Filter** | By risk threshold, vendor, category |

---

## 5. VENDOR COMPARISON (`/vendors/compare`)

### Layout
```
┌───────────────────────────────────────────────────────┐
│  Vendor Comparison — Tender: Office Renovation        │
│                                                       │
│  ┌─ Vendor A ──┐ ┌─ Vendor B ──┐ ┌─ Vendor C ──┐   │
│  │  BuildCorp   │ │  SteelPro   │ │  ConMat      │   │
│  │  Score: 7.4  │ │  Score: 6.8 │ │  Score: 5.2  │   │
│  │  #1 ★        │ │  #2         │ │  #3          │   │
│  └──────────────┘ └─────────────┘ └──────────────┘   │
│                                                       │
│        ┌─ Radar Chart ─────────────┐                  │
│        │       Delivery            │                  │
│        │      ╱    ╲              │                  │
│        │   Quality   Pricing      │                  │
│        │      ╲    ╱              │                  │
│        │     Contract Terms        │                  │
│        └───────────────────────────┘                  │
│                                                       │
│  ── Counterfactual ──────────────────────────────     │
│  "Vendor B would outrank A if contract_terms          │
│   scored 0.4 points higher"                           │
│                                                       │
│  Delivery Reliability  [━━━━━━━●━━] 1.8              │
│  Pricing               [━━━━━━●━━━] 1.6              │
│  Quality History        [━━━━━●━━━━] 1.4              │
│  Contract Terms         [━━●━━━━━━━] 0.6  ← adjust   │
│                                                       │
│                                              [🎙]     │
└───────────────────────────────────────────────────────┘
```

### Key Interactions
| Interaction | Behavior |
|-------------|----------|
| **Slider drag** | Instant ranking recompute (<300ms). Cards re-order with spring animation (400ms). Counterfactual text updates. |
| **Radar chart** | Recharts radar with vendor overlays. Hover shows exact score per criterion. |
| **Voice: "Why did Vendor B lose?"** | Spoken counterfactual explanation. Flipping criterion slider pulses to draw attention. |

---

## 6. NEGOTIATION SIMULATOR (`/negotiation-sim`)

### Layout
```
┌───────────────────────────────────────────────────┐
│  Negotiation Simulator                            │
│  Contract: Vendor Agreement 2026                  │
│                                                   │
│  ┌─ Call Interface ───────────────────────────┐   │
│  │                                             │   │
│  │  ≋≋≋≋≋ Vendor speaking ≋≋≋≋≋              │   │
│  │                                             │   │
│  │  Transcript:                                │   │
│  │  "We agreed on 30 days net payment terms    │   │
│  │   for all deliveries under this contract."  │   │
│  │                                             │   │
│  └─────────────────────────────────────────────┘   │
│                                                   │
│  ┌─ ⚠️ CONTRADICTION DETECTED ────────────────┐   │
│  │                                             │   │
│  │  Vendor claims: "30 days net payment"       │   │
│  │  Contract says: "15 calendar days" (§4.2)   │   │
│  │                                             │   │
│  │  [View Clause →]                            │   │
│  └─────────────────────────────────────────────┘   │
│                                                   │
│  [▶ Start Simulation]  [⟲ Reset]                  │
└───────────────────────────────────────────────────┘
```

### Animation Sequence
1. User clicks "Start Simulation"
2. Waveform animation begins (driven by audio amplitude)
3. Transcript text streams in word-by-word (200ms per word)
4. 2-second pause after transcript complete
5. Contradiction alert card slides in from bottom with red accent (spring animation, 500ms)
6. TTS explanation plays automatically
7. Cited clause section pulses with highlight

---

## 7. COLLUSION GRAPH (`/collusion`)

### Layout
- Full-width D3 force-directed graph
- Vendor nodes sized by bid count
- Cluster colors: distinct hues per community (from Louvain)
- Edge thickness = signal strength
- Click edge → side panel with signal type + source data
- Click node → vendor detail card

---

## 8. AUDIT TRAIL (`/audit`)

### Layout
```
┌────────────────────────────────────────────────┐
│  Audit Trail                     [Filter ▾]    │
│                                                │
│  ┌─ 10:05 AM · AI ─────────────────────────┐  │
│  │ contract_scored — Vendor Agreement 2026   │  │
│  │ Score: 72 | 3 high-risk clauses          │  │
│  │ ▸ View full reasoning + citations         │  │
│  └───────────────────────────────────────────┘  │
│  ┌─ 10:10 AM · AI ─────────────────────────┐  │
│  │ ghost_po_scored — PO-214                  │  │
│  │ Risk: 82% | 3 driving signals            │  │
│  │ ▸ View full reasoning + citations         │  │
│  └───────────────────────────────────────────┘  │
└────────────────────────────────────────────────┘
```

### Features
- Chronological feed, newest first
- Filter by entity_type, action, actor, date range
- Each entry expandable to full reasoning + citation chain
- Citations are clickable links to source entities

---

## 9. CROSS-CUTTING UX RULES

| Rule | Implementation |
|------|---------------|
| **No bare spinners** | Every async action shows named stage |
| **Confidence indicators** | Low-confidence AI outputs show amber "Lower confidence" tag |
| **Error states** | Name what failed + offer retry button |
| **Empty states** | Descriptive message + primary CTA |
| **Voice response panel** | Slides up from bottom, 300px height, shows transcript + citations. Dismissable. Doesn't obscure main content. |
| **Keyboard shortcuts** | `M` = toggle mic, `Esc` = dismiss voice panel, `/` = search |
| **Responsive** | Sidebar collapses to hamburger at <1024px. Two-panel views stack vertically at <768px. |
| **Accessibility** | All interactive elements have aria-labels. Risk tiers use patterns in addition to colors. Focus rings on tab navigation. |
