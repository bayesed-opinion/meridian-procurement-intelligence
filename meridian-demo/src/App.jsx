import React, { useState, useEffect, useRef, useMemo } from "react";
import * as d3 from "d3";
import {
  FileText, Radar, Scale, PhoneCall, Share2, ScrollText,
  ChevronDown, ChevronRight, X, Play, RotateCw, AlertTriangle, Link2, MapPin,
  Mic, LayoutDashboard, Volume2, Square
} from "lucide-react";

/* ============================================================
   MERIDIAN — AI Procurement Analyst (frontend prototype)
   Design system: "analyst's control room"
   - blueprint blue (--cite) is reserved ONLY for citations
   - risk tier colors are the core vocabulary
   - mono type = evidence (clause refs, IDs, signals)
   ============================================================ */

const css = `
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

:root{
  --ink:#16211F; --ink-soft:#4A5652; --paper:#F7F8F6; --surface:#FFFFFF;
  --line:#D8DDD9; --accent:#0F5C4E; --accent-soft:#E3EEEB;
  --risk-low:#3E7C59; --risk-low-bg:#E7F0EA;
  --risk-med:#C2860A; --risk-med-bg:#F8EFD9;
  --risk-high:#B3362B; --risk-high-bg:#F7E4E1;
  --cite:#1F4E79; --cite-bg:#E4ECF4;
  --font-display:'Archivo',system-ui,sans-serif;
  --font-body:'IBM Plex Sans',system-ui,sans-serif;
  --font-mono:'IBM Plex Mono',ui-monospace,monospace;
}
*{box-sizing:border-box;margin:0;padding:0}
.mer-app{display:flex;height:100vh;width:100%;background:var(--paper);color:var(--ink);font-family:var(--font-body);font-size:14px;overflow:hidden}
.mono{font-family:var(--font-mono)}
.disp{font-family:var(--font-display)}

/* rail */
.rail{width:216px;min-width:216px;border-right:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column;padding:16px 10px}
.rail-brand{display:flex;align-items:baseline;gap:8px;padding:6px 10px 18px}
.rail-brand .name{font-family:var(--font-display);font-weight:700;font-size:19px;letter-spacing:.02em}
.rail-brand .tick{width:9px;height:9px;background:var(--accent);display:inline-block}
.rail-item{display:flex;align-items:center;gap:10px;padding:9px 10px;border-radius:6px;cursor:pointer;color:var(--ink-soft);font-weight:500;border:none;background:none;width:100%;text-align:left;font-size:13.5px;transition:background .15s}
.rail-item:hover{background:var(--paper)}
.rail-item.on{background:var(--accent-soft);color:var(--accent)}
.rail-sec{font-family:var(--font-mono);font-size:10px;letter-spacing:.12em;color:var(--ink-soft);padding:14px 10px 6px;text-transform:uppercase}
.sim-badge{margin-top:auto;font-family:var(--font-mono);font-size:10.5px;color:var(--ink-soft);border:1px dashed var(--line);border-radius:6px;padding:8px 10px;line-height:1.5}
.sim-badge b{color:var(--risk-med);font-weight:500}

/* main */
.main{flex:1;display:flex;overflow:hidden}
.canvas{flex:1;overflow-y:auto;padding:26px 30px}
.pagehead{margin-bottom:18px}
.eyebrow{font-family:var(--font-mono);font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin-bottom:5px}
.pagetitle{font-family:var(--font-display);font-weight:600;font-size:24px;letter-spacing:-.01em}
.pagesub{color:var(--ink-soft);margin-top:5px;max-width:640px;line-height:1.5}

/* cards */
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px}
.card-h{padding:12px 16px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}
.card-h .t{font-weight:600;font-size:13px}
.card-h .m{font-family:var(--font-mono);font-size:11px;color:var(--ink-soft)}

/* chips */
.chip{font-family:var(--font-mono);font-size:10.5px;font-weight:500;letter-spacing:.06em;padding:3px 8px;border-radius:4px;text-transform:uppercase;white-space:nowrap}
.chip.low{color:var(--risk-low);background:var(--risk-low-bg)}
.chip.med{color:var(--risk-med);background:var(--risk-med-bg)}
.chip.high{color:var(--risk-high);background:var(--risk-high-bg)}

/* citation */
.cite{font-family:var(--font-mono);font-size:11px;color:var(--cite);background:var(--cite-bg);border:none;border-radius:4px;padding:2px 7px;cursor:pointer;display:inline-flex;align-items:center;gap:5px;transition:filter .15s}
.cite:hover{filter:brightness(.93)}

/* clause rows */
.clause-row{display:flex;gap:12px;padding:13px 16px;border-bottom:1px solid var(--line);cursor:pointer;transition:background .15s;align-items:flex-start}
.clause-row:last-child{border-bottom:none}
.clause-row:hover{background:var(--paper)}
.clause-row.sel{background:var(--cite-bg)}
.clause-row .ref{font-family:var(--font-mono);font-size:11.5px;color:var(--ink-soft);min-width:34px;padding-top:2px}
.clause-row .why{color:var(--ink-soft);font-size:12.5px;margin-top:3px;line-height:1.45}

/* doc view */
.doc{font-size:12.5px;line-height:1.65;padding:18px;color:var(--ink)}
.doc .cl{padding:7px 10px;border-radius:6px;margin-bottom:2px;transition:background .3s}
.doc .cl .num{font-family:var(--font-mono);font-size:10.5px;color:var(--ink-soft);margin-right:8px}
.doc .cl.hl-high{background:var(--risk-high-bg)}
.doc .cl.hl-med{background:var(--risk-med-bg)}
.doc .cl.pulse{animation:pulse 1.2s ease 2}
@keyframes pulse{0%,100%{background:var(--surface)}50%{background:var(--risk-high-bg)}}
mark{background:transparent;border-bottom:2px solid var(--risk-high);font-weight:600;color:inherit}

/* score */
.score-num{font-family:var(--font-display);font-weight:700;font-size:56px;line-height:1;letter-spacing:-.02em}
.driver{display:flex;align-items:flex-start;gap:10px;padding:10px 0;border-top:1px solid var(--line)}
.driver .n{font-family:var(--font-mono);font-size:11px;color:var(--ink-soft);padding-top:2px}

/* table */
.tbl{width:100%;border-collapse:collapse}
.tbl th{font-family:var(--font-mono);font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-soft);text-align:left;padding:10px 16px;border-bottom:1px solid var(--line);font-weight:500}
.tbl td{padding:12px 16px;border-bottom:1px solid var(--line);vertical-align:middle}
.tbl tr.row{cursor:pointer;transition:background .15s}
.tbl tr.row:hover{background:var(--paper)}
.riskbar{height:5px;border-radius:3px;background:var(--line);width:110px;overflow:hidden}
.riskbar>div{height:100%;border-radius:3px}
.sig{display:grid;grid-template-columns:210px 1fr 150px;gap:12px;align-items:center;padding:7px 0}
.sig .name{font-family:var(--font-mono);font-size:11.5px;color:var(--ink-soft)}
.benchbar{position:relative;height:14px;background:var(--paper);border:1px solid var(--line);border-radius:4px}
.benchbar .val{position:absolute;top:0;left:0;height:100%;border-radius:3px;opacity:.85}
.benchbar .mark{position:absolute;top:-3px;width:2px;height:20px;background:var(--ink)}

/* vendor cards */
.vgrid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.crit{display:grid;grid-template-columns:1fr 44px;gap:10px;padding:10px 16px;border-top:1px solid var(--line);transition:background .2s}
.crit.hl{background:var(--risk-med-bg)}
.crit .r{color:var(--ink-soft);font-size:12px;margin-top:2px;line-height:1.4}
.crit .pts{font-family:var(--font-mono);font-size:15px;font-weight:500;text-align:right}
.cfact{border-left:3px solid var(--risk-med);background:var(--risk-med-bg);border-radius:0 8px 8px 0;padding:14px 16px;font-size:14.5px;line-height:1.55}

/* simulator */
.simwrap{display:grid;grid-template-columns:1.15fr .85fr;gap:16px}
.tline{display:flex;gap:12px;padding:9px 0;opacity:0;transform:translateY(6px);animation:tin .35s forwards}
@keyframes tin{to{opacity:1;transform:none}}
.tline .ts{font-family:var(--font-mono);font-size:10.5px;color:var(--ink-soft);min-width:44px;padding-top:3px}
.tline .who{font-family:var(--font-mono);font-size:10.5px;min-width:64px;padding-top:3px}
.tline.vendor .who{color:var(--risk-med)}
.tline.agent .who{color:var(--accent)}
.flagcard{border:1px solid var(--risk-high);background:var(--risk-high-bg);border-radius:10px;padding:16px;animation:flin .45s ease}
@keyframes flin{from{opacity:0;transform:translateX(24px)}to{opacity:1;transform:none}}
.wave{display:flex;align-items:center;gap:2px;height:26px}
.wave i{width:3px;background:var(--accent);border-radius:2px;animation:wv 1s infinite ease-in-out}
@keyframes wv{0%,100%{height:22%}50%{height:95%}}

/* graph */
.gwrap{display:grid;grid-template-columns:1fr 300px;gap:16px}
.legend{font-family:var(--font-mono);font-size:11px;color:var(--ink-soft);display:flex;gap:16px;align-items:center}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-right:5px}

/* evidence panel */
.epanel{width:360px;min-width:360px;border-left:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column;animation:ein .25s ease}
@keyframes ein{from{transform:translateX(24px);opacity:0}to{transform:none;opacity:1}}
.epanel-h{padding:14px 16px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center}
.ebadge{font-family:var(--font-mono);font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--cite);background:var(--cite-bg);padding:3px 8px;border-radius:4px}
.equote{background:var(--paper);border:1px solid var(--line);border-left:3px solid var(--cite);border-radius:0 8px 8px 0;padding:12px 14px;font-size:12.5px;line-height:1.6;margin:12px 0}
.ekv{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line);font-size:12px}
.ekv .k{color:var(--ink-soft)}.ekv .v{font-family:var(--font-mono)}
.btn{font-family:var(--font-body);font-weight:500;font-size:13px;border-radius:7px;padding:8px 14px;cursor:pointer;border:1px solid var(--line);background:var(--surface);display:inline-flex;align-items:center;gap:7px;transition:filter .15s}
.btn:hover{filter:brightness(.97)}
.btn.pri{background:var(--accent);border-color:var(--accent);color:#fff}
.iconbtn{border:none;background:none;cursor:pointer;color:var(--ink-soft);padding:4px;border-radius:5px}
.iconbtn:hover{background:var(--paper)}
.audit-row{display:grid;grid-template-columns:130px 110px 1fr 90px;gap:14px;padding:10px 16px;border-bottom:1px solid var(--line);font-family:var(--font-mono);font-size:11.5px;align-items:center}
/* dashboard */
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:16px}
.stat{padding:16px;cursor:pointer;transition:border-color .15s}
.stat:hover{border-color:var(--accent)}
.stat .big{font-family:var(--font-display);font-weight:700;font-size:34px;line-height:1.1}
.stat .lbl{font-size:12.5px;color:var(--ink-soft);margin-top:3px}
.stat .sub{font-family:var(--font-mono);font-size:10.5px;color:var(--ink-soft);margin-top:6px}

/* voice */
.micdock{position:sticky;bottom:14px;display:flex;justify-content:flex-end;pointer-events:none;margin-top:18px}
.micpanel{pointer-events:auto;background:var(--surface);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 28px rgba(22,33,31,.12);padding:12px 14px;display:flex;gap:12px;max-width:460px;align-items:flex-start}
.micbtn{width:42px;height:42px;min-width:42px;border-radius:50%;border:none;cursor:pointer;background:var(--accent);color:#fff;display:inline-flex;align-items:center;justify-content:center;position:relative}
.micbtn.idle::after{content:"";position:absolute;inset:-5px;border-radius:50%;border:2px solid var(--accent);opacity:.35;animation:mpulse 2s infinite}
@keyframes mpulse{0%{transform:scale(.9);opacity:.4}70%{transform:scale(1.3);opacity:0}100%{opacity:0}}
.qchip{border:1px solid var(--line);background:var(--paper);border-radius:16px;padding:5px 11px;font-size:12px;cursor:pointer;transition:border-color .15s,color .15s}
.qchip:hover{border-color:var(--accent);color:var(--accent)}
.capt{font-size:13px;line-height:1.55;min-height:20px}
.dots i{display:inline-block;width:4px;height:4px;border-radius:50%;background:var(--ink-soft);margin-right:3px;animation:dot 1s infinite}
.dots i:nth-child(2){animation-delay:.15s}.dots i:nth-child(3){animation-delay:.3s}
@keyframes dot{0%,100%{opacity:.25}50%{opacity:1}}

/* vendor sliders + confidence */
.slider{width:100%;accent-color:var(--accent);cursor:pointer}
.leader{display:flex;align-items:center;gap:10px;padding:12px 16px;margin-bottom:14px;animation:flin .35s ease}
.conftag{font-family:var(--font-mono);font-size:9.5px;letter-spacing:.06em;color:var(--ink-soft);border:1px dashed var(--line);border-radius:4px;padding:2px 6px;text-transform:uppercase;white-space:nowrap}

@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}
`;

/* ================= FIXTURE DATA (deterministic — demo-safe) ================= */

const CONTRACT = {
  name: "Subcontract Agreement — Apex Steelworks Pvt Ltd",
  file: "apex-steel-subcontract-r3.pdf", pages: 14, score: 68,
  clauses: [
    { ref:"2.1", tier:"low",  page:2, title:"Scope of Work",
      text:"Vendor shall supply and deliver Fe500D rebar, structural steel sections, and associated fixings per Schedule A quantities to the Tower B site.",
      why:"Standard scope language. Quantities are cross-referenced to Schedule A.", risky:null },
    { ref:"3.4", tier:"med",  page:4, title:"Payment Terms",
      text:"All invoices raised by the Vendor shall be payable by the Purchaser within 15 days of invoice date, without set-off or deduction of any kind.",
      why:"Short 15-day window with a no-set-off clause removes your ability to withhold against defective delivery.", risky:"within 15 days of invoice date, without set-off or deduction" },
    { ref:"4.2", tier:"low",  page:5, title:"Delivery Schedule",
      text:"Deliveries shall follow the fortnightly call-off schedule issued by the Purchaser's site engineer, with 15 days advance notice per lot.",
      why:"Balanced. Call-off control stays with purchaser.", risky:null },
    { ref:"5.1", tier:"high", page:6, title:"Liability & Indemnity",
      text:"The Purchaser shall indemnify the Vendor against all claims, losses and damages howsoever arising, without limitation, including consequential loss.",
      why:"Uncapped, one-way indemnity flowing from you to the vendor, explicitly including consequential loss.", risky:"without limitation, including consequential loss" },
    { ref:"6.3", tier:"high", page:8, title:"Termination",
      text:"The Vendor may terminate this Agreement for convenience upon seven (7) days written notice. The Purchaser may terminate only for uncured material breach.",
      why:"Asymmetric: vendor can exit for convenience in 7 days; you cannot. High schedule-risk on a critical-path material.", risky:"Vendor may terminate this Agreement for convenience upon seven (7) days written notice" },
    { ref:"7.2", tier:"med",  page:9, title:"Force Majeure", confidence:"low",
      text:"Vendor shall be excused from performance for any event beyond its reasonable control, including market conditions affecting steel supply.",
      why:"'Market conditions' inside force majeure lets ordinary price movement excuse non-delivery.", risky:"including market conditions affecting steel supply" },
    { ref:"8.1", tier:"high", page:10, title:"Price Escalation",
      text:"Unit prices may be revised by the Vendor in line with prevailing market indices, effective from the date of the Vendor's written notice.",
      why:"Unilateral escalation with no cap, no index formula, no purchaser consent step.", risky:"may be revised by the Vendor in line with prevailing market indices" },
    { ref:"9.4", tier:"med",  page:12, title:"Dispute Resolution",
      text:"Disputes shall be referred to sole arbitration by an arbitrator appointed by the Vendor, seated at the Vendor's registered office.",
      why:"Vendor appoints the arbitrator and hosts the seat — a structural disadvantage in any dispute.", risky:"arbitrator appointed by the Vendor" },
  ],
};
const DRIVERS = ["5.1","6.3","8.1"];

const POS = [
  { id:"PO-1042", vendor:"Apex Steelworks", material:"Fe500D Rebar", value:"₹48.2L", due:"24 Jul 2026", risk:82,
    signals:[
      {name:"late_delivery_rate", label:"Vendor late-delivery rate", val:34, bench:11, unit:"%"},
      {name:"order_size_dev", label:"PO value vs vendor typical order", val:320, bench:100, unit:"% of typical"},
      {name:"dispute_freq", label:"Historical dispute frequency", val:18, bench:6, unit:"%"},
      {name:"contract_risk", clauseRef:"3.4", label:"Payment clause flagged in signed contract — 15 days net, no set-off (inherited from contract store)"},
    ]},
  { id:"PO-1038", vendor:"Orion Cement", material:"Ready-mix M35", value:"₹22.6L", due:"18 Jul 2026", risk:74,
    signals:[
      {name:"price_volatility", label:"Category price volatility (90d)", val:19, bench:7, unit:"%"},
      {name:"late_delivery_rate", label:"Vendor late-delivery rate", val:21, bench:11, unit:"%"},
    ]},
  { id:"PO-1051", vendor:"BlueRock Steel", material:"Structural Steel IS2062", value:"₹61.0L", due:"02 Aug 2026", risk:61,
    signals:[
      {name:"time_to_delivery", label:"Lead time vs category benchmark", val:41, bench:28, unit:" days"},
      {name:"price_volatility", label:"Category price volatility (90d)", val:12, bench:7, unit:"%"},
    ]},
  { id:"PO-1029", vendor:"GreenField Supplies", material:"Electrical Conduit", value:"₹8.4L", due:"15 Jul 2026", risk:45,
    signals:[ {name:"dispute_freq", label:"Historical dispute frequency", val:9, bench:6, unit:"%"} ]},
  { id:"PO-1033", vendor:"Deccan Gypsum", material:"Drywall & Framing", value:"₹6.1L", due:"21 Jul 2026", risk:28,
    signals:[ {name:"late_delivery_rate", label:"Vendor late-delivery rate", val:12, bench:11, unit:"%"} ]},
];

const RUBRIC = [
  { crit:"Price competitiveness", short:"Price", a:{pts:2, r:"Lowest conforming bid; 6.2% under engineer's estimate."}, b:{pts:1, r:"3.1% above lowest bid; within tolerance band."} },
  { crit:"Delivery track record", short:"Delivery", a:{pts:1, r:"34% late-delivery rate across 12 tracked POs (24 mo)."}, b:{pts:2, r:"4% late-delivery rate across 9 tracked POs (24 mo)."} },
  { crit:"Financial stability", short:"Financial", a:{pts:2, r:"Positive working capital 3 consecutive FYs; no liens."}, b:{pts:2, r:"Positive working capital; recent credit upgrade."} },
  { crit:"Compliance & certifications", short:"Compliance", a:{pts:1, r:"ISO 9001 lapsed May 2026; renewal in progress."}, b:{pts:1, r:"ISO 9001 current; BIS licence pending for one section size."} },
  { crit:"Capacity headroom", short:"Capacity", a:{pts:1, r:"Bid volume = 3.2× vendor's typical order size."}, b:{pts:0, r:"Bid volume exceeds stated monthly rolling capacity."} },
  { crit:"Contract terms favorability", short:"Terms", a:{pts:0, r:"Uncapped one-way indemnity (clause 5.1) and unilateral price escalation (8.1) suppress this score.", clauseRef:"5.1"}, b:{pts:2, r:"Draft terms balanced — capped liability, mutual termination rights."} },
];
const VENDOR_A = "Apex Steelworks", VENDOR_B = "BlueRock Steel";

const TRANSCRIPT = [
  { t:"00:04", who:"Agent",  cls:"agent",  text:"Calling about PO-1042 — the flagged rebar lot for Tower B. Can you confirm dispatch this Friday?" },
  { t:"00:11", who:"Vendor", cls:"vendor", text:"Friday is confirmed for lot one. Lot two moves to the following week — mill delay on our side." },
  { t:"00:19", who:"Agent",  cls:"agent",  text:"Understood. And invoicing — you'll raise it on dispatch as usual?" },
  { t:"00:26", who:"Vendor", cls:"vendor", text:"Yes, and as per our agreement, payment is due in 30 days, so there's plenty of buffer on your side.", contradiction:true },
  { t:"00:33", who:"Agent",  cls:"agent",  text:"I'm seeing 15 days net in the signed contract — clause 3.4. I'll flag this for the procurement lead." },
];

const GRAPH = {
  nodes: [
    {id:"Sharma Infra", c:1},{id:"Sharma Trading", c:1},{id:"GreenField Supplies", c:1},
    {id:"Orion Cement", c:2},{id:"Polaris Cement", c:2},
    {id:"Apex Steelworks", c:0},{id:"BlueRock Steel", c:0},{id:"Deccan Gypsum", c:0},
    {id:"Kaveri Aggregates", c:0},{id:"Trident Glass", c:0},{id:"Everest Scaffolding", c:0},
    {id:"NovaTile Works", c:0},{id:"Hilltop Timber", c:0},{id:"Sunrise Paints", c:0},
    {id:"MetroPipe Co", c:0},{id:"Zenith Electricals", c:0},{id:"Coastal RMC", c:0},
    {id:"Aravalli Stone", c:0},{id:"Prime Fixings", c:0},{id:"UrbanForm Precast", c:0},
  ],
  links: [
    { source:"Sharma Infra", target:"Sharma Trading", w:3, signal:"Shared submission IP 103.94.211.6 · same registered address (Plot 14, MIDC Phase II) · director overlap: R. Sharma", kind:"IP + registration + director" },
    { source:"Sharma Trading", target:"GreenField Supplies", w:2, signal:"Shared submission IP 103.94.211.6 · bids submitted 41 seconds apart on tender T-2091", kind:"IP + timing" },
    { source:"Sharma Infra", target:"GreenField Supplies", w:2, signal:"GreenField's bid priced 1.8–2.2% above Sharma Infra across 4 consecutive tenders (cover-bid pattern)", kind:"Price pattern" },
    { source:"Orion Cement", target:"Polaris Cement", w:3, signal:"Identical bank account for EMD refund (HDFC ****4471) · bids 38 seconds apart on tender T-2088", kind:"Bank + timing" },
  ],
  clusters: [
    { id:1, label:"Cluster A — Sharma group", score:87, members:["Sharma Infra","Sharma Trading","GreenField Supplies"] },
    { id:2, label:"Cluster B — cement pair", score:79, members:["Orion Cement","Polaris Cement"] },
  ],
};

const AUDIT = [
  { ts:"2026-07-10 14:22:08", type:"RISK_FLAG",  ref:"clause 5.1", detail:"Uncapped indemnity flagged HIGH on apex-steel-subcontract-r3.pdf p.6" },
  { ts:"2026-07-10 14:22:08", type:"RISK_FLAG",  ref:"clause 6.3", detail:"Asymmetric termination flagged HIGH on apex-steel-subcontract-r3.pdf p.8" },
  { ts:"2026-07-10 14:22:09", type:"SCORE",      ref:"contract",   detail:"Contract risk score computed: 68/100 (drivers 5.1, 6.3, 8.1)" },
  { ts:"2026-07-10 13:40:51", type:"WATCHLIST",  ref:"PO-1042",    detail:"Ghost PO risk 82 — late_delivery_rate 34% vs 11% benchmark" },
  { ts:"2026-07-10 11:05:17", type:"COLLUSION",  ref:"cluster A",  detail:"Shared IP 103.94.211.6 across 3 'competing' bidders on T-2091" },
  { ts:"2026-07-09 16:48:33", type:"CALL_FLAG",  ref:"PO-1042",    detail:"Vendor stated 30-day payment on call — contradicts clause 3.4 (15 days)" },
  { ts:"2026-07-09 10:12:40", type:"VENDOR_EVAL",ref:"T-2091",     detail:"Rubric scored: Apex 7/10, BlueRock 6/10 — counterfactual generated" },
];

const tierColor = (t)=> t==="high" ? "var(--risk-high)" : t==="med" ? "var(--risk-med)" : "var(--risk-low)";
const riskColor = (r)=> r>=70 ? "var(--risk-high)" : r>=45 ? "var(--risk-med)" : "var(--risk-low)";

/* ================= SHARED PIECES ================= */

function TierChip({tier}){ return <span className={`chip ${tier}`}>{tier}</span>; }

function CiteBtn({children, onClick}){
  return <button className="cite" onClick={(e)=>{e.stopPropagation(); onClick();}}><Link2 size={11}/>{children}</button>;
}

function ScoreArc({score}){
  const [v,setV]=useState(0);
  useEffect(()=>{ let s=0; const iv=setInterval(()=>{ s+=2; if(s>=score){s=score;clearInterval(iv);} setV(s); },18); return ()=>clearInterval(iv); },[score]);
  const R=64, C=Math.PI*R, off=C-(v/100)*C;
  return (
    <svg width="170" height="100" viewBox="0 0 170 100" role="img" aria-label={`Contract risk score ${score} of 100`}>
      <path d={`M 21 92 A ${R} ${R} 0 0 1 149 92`} fill="none" stroke="var(--line)" strokeWidth="11" strokeLinecap="round"/>
      <path d={`M 21 92 A ${R} ${R} 0 0 1 149 92`} fill="none" stroke={riskColor(score)} strokeWidth="11" strokeLinecap="round"
        strokeDasharray={C} strokeDashoffset={off} style={{transition:"stroke-dashoffset .1s linear"}}/>
      <text x="85" y="78" textAnchor="middle" className="score-num" style={{fill:"var(--ink)",fontSize:"42px",fontFamily:"var(--font-display)",fontWeight:700}}>{v}</text>
      <text x="85" y="95" textAnchor="middle" style={{fill:"var(--ink-soft)",fontSize:"10px",fontFamily:"var(--font-mono)"}}>RISK / 100</text>
    </svg>
  );
}

function EvidencePanel({evidence, onClose, goAudit}){
  if(!evidence) return null;
  return (
    <aside className="epanel">
      <div className="epanel-h">
        <span className="ebadge">{evidence.badge}</span>
        <button className="iconbtn" onClick={onClose} aria-label="Close evidence panel"><X size={16}/></button>
      </div>
      <div style={{padding:"16px", overflowY:"auto"}}>
        <div className="disp" style={{fontWeight:600, fontSize:15, marginBottom:4}}>{evidence.title}</div>
        <div className="mono" style={{fontSize:11, color:"var(--ink-soft)"}}>{evidence.source}</div>
        <div className="equote">
          {evidence.quoteParts
            ? evidence.quoteParts.map((p,i)=> p.mark ? <mark key={i}>{p.text}</mark> : <span key={i}>{p.text}</span>)
            : evidence.quote}
        </div>
        {evidence.kv && evidence.kv.map((row,i)=>(
          <div className="ekv" key={i}><span className="k">{row.k}</span><span className="v">{row.v}</span></div>
        ))}
        {evidence.note && <p style={{fontSize:12.5, color:"var(--ink-soft)", lineHeight:1.55, marginTop:12}}>{evidence.note}</p>}
        <button className="btn" style={{marginTop:16}} onClick={goAudit}><ScrollText size={14}/> View in audit log</button>
      </div>
    </aside>
  );
}

/* helper: build highlighted quote parts from clause text + risky span */
function clauseQuote(cl){
  if(!cl.risky) return { quote: `"${cl.text}"` };
  const i = cl.text.indexOf(cl.risky);
  if(i<0) return { quote: `"${cl.text}"` };
  return { quoteParts: [
    {text:'"'+cl.text.slice(0,i)}, {text:cl.text.slice(i,i+cl.risky.length), mark:true}, {text:cl.text.slice(i+cl.risky.length)+'"'}
  ]};
}
function clauseEvidence(cl){
  return {
    badge:"Source · Clause", title:`Clause ${cl.ref} — ${cl.title}`,
    source:`${CONTRACT.file} · page ${cl.page}`,
    ...clauseQuote(cl),
    kv:[ {k:"Risk tier", v:cl.tier.toUpperCase()}, {k:"Confidence", v:(cl.confidence||"high").toUpperCase()}, {k:"Document", v:CONTRACT.file}, {k:"Page", v:String(cl.page)} ],
    note: cl.why,
  };
}

/* ================= VOICE LAYER =================
   Browser TTS (speechSynthesis) — no network dependency.
   Captions always render even where TTS is unavailable, so the
   cited-evidence-on-screen guarantee never depends on audio. */

function speak(text, onEnd){
  try{
    if(typeof window==="undefined" || !window.speechSynthesis){ return false; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/PO-/g,"P O "));
    u.rate = 1.03;
    u.onend = ()=> onEnd && onEnd();
    u.onerror = ()=> onEnd && onEnd();
    window.speechSynthesis.speak(u);
    return true;
  }catch(e){ return false; }
}
function stopSpeak(){ try{ window.speechSynthesis && window.speechSynthesis.cancel(); }catch(e){} }

/* streams caption words; ties lifecycle to TTS when available */
function useCaption(){
  const [words,setWords]=useState([]);
  const [shown,setShown]=useState(0);
  const [speaking,setSpeaking]=useState(false);
  const iv=useRef(null);
  const start=(text)=>{
    const w=text.split(" ");
    setWords(w); setShown(0); setSpeaking(true);
    clearInterval(iv.current);
    iv.current=setInterval(()=> setShown(s=>{
      if(s>=w.length){ clearInterval(iv.current); return s; }
      return s+1;
    }), 240);
    const hasAudio = speak(text, ()=> setSpeaking(false));
    if(!hasAudio) setTimeout(()=> setSpeaking(false), w.length*240+400);
  };
  const stop=()=>{ clearInterval(iv.current); stopSpeak(); setSpeaking(false); setShown(words.length); };
  useEffect(()=>()=>{ clearInterval(iv.current); stopSpeak(); },[]);
  return { text:words.slice(0,shown).join(" "), speaking, start, stop, hasContent:words.length>0 };
}

/* Docked voice assistant. Real STT lives behind /voice/query in the build;
   here the mic simulates listening and offers the scripted intents, but the
   answer path (caption stream + TTS + on-screen citation highlight) is the
   real interaction pattern from the blueprint. */
function VoiceMic({queries, onCite}){
  const [st,setSt]=useState("idle"); // idle | listening | processing | speaking
  const [heard,setHeard]=useState(null);
  const cap=useCaption();
  const t=useRef(null);

  const ask=(item)=>{
    setHeard(item.q); setSt("processing");
    clearTimeout(t.current);
    t.current=setTimeout(()=>{
      setSt("speaking");
      cap.start(item.a);
      onCite && onCite(item.ref);
    }, 700);
  };
  useEffect(()=>{ if(st==="speaking" && !cap.speaking) setSt("idle"); },[cap.speaking, st]);
  useEffect(()=>()=>clearTimeout(t.current),[]);

  return (
    <div className="micdock">
      <div className="micpanel">
        <button
          className={`micbtn ${st==="idle"?"idle":""}`}
          aria-label="Ask Meridian"
          onClick={()=>{ if(st==="speaking"){ cap.stop(); setSt("listening"); } else setSt(st==="idle"?"listening":"idle"); }}>
          {st==="speaking" ? <Volume2 size={17}/> : <Mic size={17}/>}
        </button>
        <div style={{flex:1, minWidth:260}}>
          <div className="mono" style={{fontSize:10, letterSpacing:".1em", textTransform:"uppercase", color:"var(--ink-soft)", marginBottom:5}}>
            {st==="idle" && "Ask Meridian — voice"}
            {st==="listening" && "Listening…"}
            {st==="processing" && <span className="dots"><i/><i/><i/></span>}
            {st==="speaking" && "Speaking · citations on screen"}
          </div>
          {st==="listening" && (
            <div style={{display:"flex", gap:6, flexWrap:"wrap"}}>
              {queries.map((item,i)=>(
                <button key={i} className="qchip" onClick={()=>ask(item)}>{item.q}</button>
              ))}
            </div>
          )}
          {heard && st!=="listening" && (
            <div className="mono" style={{fontSize:11, color:"var(--ink-soft)", marginBottom:4}}>You: "{heard}"</div>
          )}
          {cap.hasContent && st!=="listening" && <div className="capt">{cap.text}</div>}
        </div>
      </div>
    </div>
  );
}

/* ================= SCREEN 0 — DASHBOARD ================= */

const BRIEFING = "Good morning. Two purchase orders need attention today. PO-1042 carries an 82 risk score, driven by a 34 percent late-delivery pattern and the 15-day no-set-off payment clause flagged in the signed Apex contract. On tender T-2091, BlueRock Steel leads Apex by one point — the gap traces to clause 5.1, the uncapped indemnity. One contract is pending review at risk 68.";

function DashboardScreen({openEvidence, go}){
  const cap=useCaption();
  const cl34 = CONTRACT.clauses.find(c=>c.ref==="3.4");
  const cl51 = CONTRACT.clauses.find(c=>c.ref==="5.1");
  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Overview</div>
        <h1 className="pagetitle">Dashboard</h1>
        <p className="pagesub">Ghost PO engine ran on schedule against all open POs. Briefing is generated once from the current scores and cached — never live-composed on page load.</p>
      </header>

      <div className="cards">
        <div className="card stat" onClick={()=>go("risk")} role="button" tabIndex={0}>
          <div className="big">1</div><div className="lbl">Contract pending review</div>
          <div className="sub">apex-steel-subcontract-r3 · risk 68</div>
        </div>
        <div className="card stat" onClick={()=>go("watchlist")} role="button" tabIndex={0}>
          <div className="big" style={{color:"var(--risk-high)"}}>2</div><div className="lbl">POs on watchlist ≥ 70</div>
          <div className="sub">PO-1042 (82) · PO-1038 (74)</div>
        </div>
        <div className="card stat" onClick={()=>go("vendors")} role="button" tabIndex={0}>
          <div className="big">1</div><div className="lbl">Vendor decision pending</div>
          <div className="sub">T-2091 · structural steel</div>
        </div>
      </div>

      <div className="card" style={{marginBottom:16}}>
        <div className="card-h">
          <span className="t" style={{display:"flex", alignItems:"center", gap:10}}>
            Morning briefing
            {cap.speaking && <span className="wave" aria-hidden="true">{[0,1,2,3,4,5].map(i=><i key={i} style={{animationDelay:`${i*0.12}s`}}/>)}</span>}
          </span>
          <span style={{display:"flex", gap:6}}>
            {cap.speaking
              ? <button className="btn" onClick={cap.stop}><Square size={13}/>Stop</button>
              : <button className="btn pri" onClick={()=>cap.start(BRIEFING)}><Volume2 size={14}/>{cap.hasContent?"Replay briefing":"Play briefing"}</button>}
          </span>
        </div>
        <div style={{padding:"14px 16px"}}>
          <div className="capt" style={{minHeight:44}}>
            {cap.hasContent ? cap.text : <span style={{color:"var(--ink-soft)"}}>Press play — the briefing is spoken aloud with captions, and every claim in it is citable below.</span>}
          </div>
          <div style={{display:"flex", gap:6, marginTop:10, flexWrap:"wrap"}}>
            <CiteBtn onClick={()=>openEvidence(clauseEvidence(cl34))}>clause 3.4 · payment terms</CiteBtn>
            <CiteBtn onClick={()=>go("watchlist")}>PO-1042 · watchlist</CiteBtn>
            <CiteBtn onClick={()=>openEvidence(clauseEvidence(cl51))}>clause 5.1 · indemnity</CiteBtn>
            <CiteBtn onClick={()=>go("vendors")}>T-2091 · counterfactual</CiteBtn>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-h"><span className="t">Recent activity</span><button className="btn" onClick={()=>go("audit")}><ScrollText size={13}/>Full audit trail</button></div>
        {AUDIT.slice(0,5).map((r,i)=>(
          <div className="audit-row" key={i}>
            <span style={{color:"var(--ink-soft)"}}>{r.ts}</span>
            <span style={{color:"var(--accent)", fontWeight:500}}>{r.type}</span>
            <span style={{fontFamily:"var(--font-body)", fontSize:12.5}}>{r.detail}</span>
            <span className="cite" style={{justifySelf:"start"}}>{r.ref}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ================= SCREEN 1 — CONTRACT RISK ================= */

const PIPELINE = [
  "Extracting text & line items (PyMuPDF · OCR fallback)",
  "Segmenting clauses with page/location references",
  "Classifying risk per clause (rubric-driven)",
  "Computing weighted contract risk score",
];

function UploadStage({onIngest}){
  const [drag,setDrag]=useState(false);
  const fileRef=useRef(null);
  const start=(name)=> onIngest(name || CONTRACT.file);
  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Pre-signature · Mode 1</div>
        <h1 className="pagetitle">Contract Risk Scoring</h1>
        <p className="pagesub">Upload a draft contract to see its risk score and riskiest clauses before you sign. PDF, DOCX, or scanned — OCR runs automatically.</p>
      </header>
      <div
        className="card"
        onDragOver={e=>{e.preventDefault(); setDrag(true);}}
        onDragLeave={()=>setDrag(false)}
        onDrop={e=>{e.preventDefault(); setDrag(false); const f=e.dataTransfer.files?.[0]; start(f?.name);}}
        onClick={()=>fileRef.current?.click()}
        role="button" tabIndex={0}
        onKeyDown={e=>{if(e.key==="Enter"||e.key===" ") fileRef.current?.click();}}
        style={{
          padding:"56px 24px", textAlign:"center", cursor:"pointer",
          border:`1.5px dashed ${drag?"var(--accent)":"var(--line)"}`,
          background:drag?"var(--accent-soft)":"var(--surface)", transition:"background .15s, border-color .15s"
        }}>
        <FileText size={30} style={{color:"var(--accent)", marginBottom:12}}/>
        <div className="disp" style={{fontWeight:600, fontSize:17, marginBottom:6}}>Drop a contract here, or click to browse</div>
        <div style={{color:"var(--ink-soft)", fontSize:12.5, marginBottom:4}}>PDF · DOCX · scanned image — max 25 MB</div>
        <div className="mono" style={{fontSize:10.5, color:"var(--ink-soft)"}}>extracted with page references so every flag can cite its source</div>
        <input ref={fileRef} type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,.tiff" style={{display:"none"}}
          onChange={e=>{const f=e.target.files?.[0]; if(f) start(f.name);}}/>
      </div>
      <div style={{marginTop:14, display:"flex", alignItems:"center", gap:10}}>
        <button className="btn" onClick={()=>start(CONTRACT.file)}><Play size={14}/>Use sample contract</button>
        <span className="mono" style={{fontSize:11, color:"var(--ink-soft)"}}>{CONTRACT.file} — Apex Steelworks subcontract, 14 pp</span>
      </div>
    </div>
  );
}

function ProcessingStage({fileName}){
  const [done,setDone]=useState(0);
  useEffect(()=>{
    const iv=setInterval(()=> setDone(d=> Math.min(d+1, PIPELINE.length)), 650);
    return ()=>clearInterval(iv);
  },[]);
  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Pre-signature · Mode 1</div>
        <h1 className="pagetitle">Analyzing contract</h1>
        <p className="pagesub mono" style={{fontSize:12}}>{fileName}</p>
      </header>
      <div className="card" style={{padding:"18px 20px", maxWidth:560}}>
        {PIPELINE.map((step,i)=>(
          <div key={i} style={{display:"flex", gap:12, alignItems:"center", padding:"9px 0", opacity: i<=done?1:.35, transition:"opacity .3s"}}>
            <span className="mono" style={{
              fontSize:11, width:20, height:20, borderRadius:"50%", display:"inline-flex",
              alignItems:"center", justifyContent:"center",
              background: i<done ? "var(--accent)" : "var(--paper)",
              color: i<done ? "#fff" : "var(--ink-soft)",
              border: i<done ? "none" : "1px solid var(--line)"
            }}>{i<done ? "✓" : i+1}</span>
            <span style={{fontSize:13, fontWeight: i===done?600:400}}>{step}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function RiskScreen({openEvidence}){
  const [stage,setStage]=useState("upload"); // upload → processing → report
  const [fileName,setFileName]=useState(CONTRACT.file);
  const [sel,setSel]=useState(null);
  const flagged = CONTRACT.clauses.filter(c=>c.tier!=="low");

  useEffect(()=>{
    if(stage!=="processing") return;
    const t=setTimeout(()=> setStage("report"), PIPELINE.length*650 + 500);
    return ()=>clearTimeout(t);
  },[stage]);

  if(stage==="upload") return <UploadStage onIngest={(n)=>{setFileName(n); setStage("processing");}}/>;
  if(stage==="processing") return <ProcessingStage fileName={fileName}/>;

  return (
    <div>
      <header className="pagehead" style={{display:"flex", justifyContent:"space-between", alignItems:"flex-end", gap:16}}>
        <div>
          <div className="eyebrow">Pre-signature · Mode 1</div>
          <h1 className="pagetitle">Contract Risk Scoring</h1>
          <p className="pagesub">{CONTRACT.name} — clause-by-clause assessment before signature. Every flag cites the exact clause it came from.</p>
        </div>
        <button className="btn" onClick={()=>{setStage("upload"); setSel(null);}}><FileText size={14}/>New contract</button>
      </header>

      <div style={{display:"grid", gridTemplateColumns:"1fr 1.1fr", gap:16, marginBottom:16}}>
        <div className="card" style={{display:"flex", alignItems:"center", gap:20, padding:"14px 20px"}}>
          <ScoreArc score={CONTRACT.score}/>
          <div style={{flex:1}}>
            <div className="mono" style={{fontSize:10.5, letterSpacing:".12em", color:"var(--ink-soft)", textTransform:"uppercase", marginBottom:6}}>Top risk drivers</div>
            {DRIVERS.map((ref,i)=>{
              const cl = CONTRACT.clauses.find(c=>c.ref===ref);
              return (
                <div className="driver" key={ref} style={i===0?{borderTop:"none"}:{}}>
                  <span className="n">{String(i+1).padStart(2,"0")}</span>
                  <div style={{flex:1}}>
                    <div style={{fontWeight:600, fontSize:13}}>{cl.title}</div>
                    <div style={{fontSize:12, color:"var(--ink-soft)"}}>{cl.why.split(".")[0]}.</div>
                  </div>
                  <CiteBtn onClick={()=>{setSel(ref); openEvidence(clauseEvidence(cl));}}>clause {cl.ref}</CiteBtn>
                </div>
              );
            })}
          </div>
        </div>

        <div className="card">
          <div className="card-h"><span className="t">Flagged clauses</span><span className="m">{flagged.length} of {CONTRACT.clauses.length} clauses flagged</span></div>
          {flagged.map(cl=>(
            <div key={cl.ref} className={`clause-row ${sel===cl.ref?"sel":""}`}
              onClick={()=>{setSel(cl.ref); openEvidence(clauseEvidence(cl));}}>
              <span className="ref">{cl.ref}</span>
              <div style={{flex:1}}>
                <div style={{display:"flex", gap:8, alignItems:"center"}}>
                  <span style={{fontWeight:600, fontSize:13}}>{cl.title}</span><TierChip tier={cl.tier}/>
                  {cl.confidence==="low" && <span className="conftag">lower confidence</span>}
                </div>
                <div className="why">{cl.why}</div>
              </div>
              <ChevronRight size={15} style={{color:"var(--ink-soft)", marginTop:4}}/>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-h"><span className="t">Document — extracted clauses</span><span className="m">{CONTRACT.file} · {CONTRACT.pages} pp · OCR verified</span></div>
        <div className="doc">
          {CONTRACT.clauses.map(cl=>{
            const q = clauseQuote(cl);
            return (
              <div key={cl.ref} className={`cl ${sel===cl.ref ? (cl.tier==="high"?"hl-high":"hl-med") : ""}`}>
                <span className="num">{cl.ref}</span>
                {q.quoteParts ? q.quoteParts.map((p,i)=> p.mark? <mark key={i}>{p.text.replace(/"/g,"")}</mark> : <span key={i}>{p.text.replace(/"/g,"")}</span>) : cl.text}
              </div>
            );
          })}
        </div>
      </div>

      <VoiceMic
        queries={[
          { q:"Any risky clauses?", ref:"5.1",
            a:"Three high-risk clauses. The most severe is clause 5.1 — an uncapped, one-way indemnity that includes consequential loss. I've highlighted it and opened the evidence." },
          { q:"Summarize the payment terms", ref:"3.4",
            a:"Clause 3.4 requires payment within 15 days of invoice, with no right of set-off — you cannot withhold against defective delivery. Highlighted on screen." },
          { q:"What would I renegotiate first?", ref:"6.3",
            a:"Clause 6.3. The vendor can walk away for convenience on 7 days notice while you cannot — on a critical-path material, that is the largest schedule risk in this contract." },
        ]}
        onCite={(ref)=>{
          const cl = CONTRACT.clauses.find(c=>c.ref===ref);
          if(cl){ setSel(ref); openEvidence(clauseEvidence(cl)); }
        }}
      />
    </div>
  );
}

/* ================= SCREEN 2 — GHOST PO WATCHLIST ================= */

function WatchlistScreen({openEvidence}){
  const [open,setOpen]=useState("PO-1042");
  const sigEvidence = (po,s)=> openEvidence({
    badge:"Source · Data signal", title:s.label,
    source:`Synthetic vendor-history dataset · ${po.vendor} · ${po.id}`,
    quote:`${s.label}: ${s.val}${s.unit} — category benchmark ${s.bench}${s.unit}.`,
    kv:[ {k:"Signal", v:s.name}, {k:"Observed", v:`${s.val}${s.unit}`}, {k:"Benchmark", v:`${s.bench}${s.unit}`}, {k:"PO", v:po.id} ],
    note:"Dataset is a labeled realistic simulation; architecture accepts a live ERP/vendor-history feed without redesign.",
  });
  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Continuous · Mode 2</div>
        <h1 className="pagetitle">Ghost PO Watchlist</h1>
        <p className="pagesub">Open POs ranked by predicted risk of dispute, delay, or overbilling — before the delivery date. Expand a row to see the driving signals.</p>
      </header>
      <div className="card">
        <table className="tbl">
          <thead><tr><th></th><th>PO</th><th>Vendor</th><th>Material</th><th>Value</th><th>Due</th><th>Risk</th></tr></thead>
          <tbody>
            {POS.map(po=>(
              <React.Fragment key={po.id}>
                <tr className="row" onClick={()=>setOpen(open===po.id?null:po.id)}>
                  <td style={{width:30}}>{open===po.id ? <ChevronDown size={14}/> : <ChevronRight size={14}/>}</td>
                  <td className="mono" style={{fontSize:12}}>{po.id}</td>
                  <td style={{fontWeight:500}}>{po.vendor}</td>
                  <td>{po.material}</td>
                  <td className="mono" style={{fontSize:12}}>{po.value}</td>
                  <td className="mono" style={{fontSize:12}}>{po.due}</td>
                  <td>
                    <div style={{display:"flex",alignItems:"center",gap:10}}>
                      <div className="riskbar"><div style={{width:`${po.risk}%`, background:riskColor(po.risk)}}/></div>
                      <span className="mono disp" style={{fontWeight:600, fontSize:15, color:riskColor(po.risk)}}>{po.risk}</span>
                    </div>
                  </td>
                </tr>
                {open===po.id && (
                  <tr><td/><td colSpan={6} style={{background:"var(--paper)"}}>
                    <div style={{padding:"6px 0 10px"}}>
                      <div className="mono" style={{fontSize:10.5, letterSpacing:".1em", textTransform:"uppercase", color:"var(--ink-soft)", marginBottom:6}}>Driving signals · observed vs benchmark</div>
                      {po.signals.map(s=>{
                        if(s.clauseRef){
                          const cl = CONTRACT.clauses.find(c=>c.ref===s.clauseRef);
                          return (
                            <div className="sig" key={s.name} style={{gridTemplateColumns:"210px 1fr auto"}}>
                              <span className="name">{s.name}</span>
                              <span style={{fontSize:12, color:"var(--ink-soft)"}}>{s.label}</span>
                              <CiteBtn onClick={()=>openEvidence(clauseEvidence(cl))}>clause {s.clauseRef}</CiteBtn>
                            </div>
                          );
                        }
                        const max=Math.max(s.val,s.bench)*1.25;
                        return (
                          <div className="sig" key={s.name}>
                            <span className="name">{s.name}</span>
                            <div className="benchbar" title={`${s.val}${s.unit} vs benchmark ${s.bench}${s.unit}`}>
                              <div className="val" style={{width:`${(s.val/max)*100}%`, background:riskColor(po.risk)}}/>
                              <div className="mark" style={{left:`${(s.bench/max)*100}%`}}/>
                            </div>
                            <span style={{display:"flex", gap:8, alignItems:"center", justifyContent:"flex-end"}}>
                              <span className="mono" style={{fontSize:12}}>{s.val}{s.unit} <span style={{color:"var(--ink-soft)"}}>/ {s.bench}{s.unit}</span></span>
                              <CiteBtn onClick={()=>sigEvidence(po,s)}>src</CiteBtn>
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </td></tr>
                )}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ================= SCREEN 3 — VENDOR COUNTERFACTUALS ================= */

const V_COLORS = { a:"#C2860A", b:"#0F5C4E" };

/* rule-based recompute — arithmetic, not generation (blueprint 5.3) */
function computeCounterfactual(ptsA, ptsB){
  const totA = ptsA.reduce((s,v)=>s+v,0), totB = ptsB.reduce((s,v)=>s+v,0);
  if (totA === totB) return { totA, totB, tie:true, text:"Currently tied — a single point on any criterion decides the ranking." };
  const leader = totA > totB ? "a" : "b";
  const runnerPts = leader==="a" ? ptsB : ptsA;
  const runnerName = leader==="a" ? VENDOR_B : VENDOR_A;
  const leaderName = leader==="a" ? VENDOR_A : VENDOR_B;
  const gap = Math.abs(totA - totB);
  let best = null;
  RUBRIC.forEach((r,i)=>{
    const need = gap + 1; // strictly outrank
    if (runnerPts[i] + need <= 2 && (!best || need < best.need)) best = { crit:r.crit, need, clauseRef:r.clauseRef };
  });
  if (!best) RUBRIC.forEach((r,i)=>{ // fall back to "would tie"
    if (runnerPts[i] + gap <= 2 && !best) best = { crit:r.crit, need:gap, tieOnly:true, clauseRef:r.clauseRef };
  });
  return { totA, totB, leader, leaderName, runnerName, best };
}

function RadarChart({ptsA, ptsB}){
  const cx=115, cy=105, R=72, n=RUBRIC.length;
  const pt=(i,v)=>{ const ang=-Math.PI/2 + (i*2*Math.PI)/n; const r=(v/2)*R; return `${cx+r*Math.cos(ang)},${cy+r*Math.sin(ang)}`; };
  const axis=(i)=>{ const ang=-Math.PI/2 + (i*2*Math.PI)/n; return {x:cx+R*Math.cos(ang), y:cy+R*Math.sin(ang), lx:cx+(R+16)*Math.cos(ang), ly:cy+(R+16)*Math.sin(ang)}; };
  return (
    <svg width="230" height="215" viewBox="0 0 230 215" role="img" aria-label="Vendor criteria radar comparison">
      {[1,2].map(ring=>(
        <polygon key={ring} points={RUBRIC.map((_,i)=>pt(i, ring)).join(" ")} fill="none" stroke="var(--line)" strokeWidth="1"/>
      ))}
      {RUBRIC.map((r,i)=>{ const a=axis(i); return (
        <g key={r.crit}>
          <line x1={cx} y1={cy} x2={a.x} y2={a.y} stroke="var(--line)" strokeWidth="1"/>
          <text x={a.lx} y={a.ly} textAnchor="middle" dominantBaseline="middle"
            style={{fontFamily:"var(--font-mono)", fontSize:"8.5px", fill:"var(--ink-soft)"}}>{r.short}</text>
        </g> );})}
      <polygon points={ptsA.map((v,i)=>pt(i,v)).join(" ")} fill={V_COLORS.a} fillOpacity=".18" stroke={V_COLORS.a} strokeWidth="1.5" style={{transition:"all .25s"}}/>
      <polygon points={ptsB.map((v,i)=>pt(i,v)).join(" ")} fill={V_COLORS.b} fillOpacity=".18" stroke={V_COLORS.b} strokeWidth="1.5" style={{transition:"all .25s"}}/>
    </svg>
  );
}

function VendorScreen({openEvidence}){
  const [hl,setHl]=useState(null);
  const [ptsA,setPtsA]=useState(RUBRIC.map(r=>r.a.pts));
  const [ptsB,setPtsB]=useState(RUBRIC.map(r=>r.b.pts));
  const cf = computeCounterfactual(ptsA, ptsB);
  const cl51 = CONTRACT.clauses.find(c=>c.ref==="5.1");

  const critEvidence=(r, vendor, cell)=> openEvidence({
    badge:"Source · Rubric score", title:`${r.crit} — ${vendor}`,
    source:"Tender T-2091 · rubric v2 · LLM-graded, 0–2 scale",
    quote:cell.r,
    kv:[ {k:"Criterion", v:r.crit}, {k:"Vendor", v:vendor}, {k:"Score", v:`${cell.pts} / 2`},
         ...(r.clauseRef ? [{k:"Cited clause", v:r.clauseRef}] : []) ],
    note: r.clauseRef
      ? "This criterion reads the same risk_signals the contract engine wrote — the flagged clause directly suppresses the vendor's terms score."
      : "Each rubric cell is graded with cited reasoning so the ranking can be challenged criterion by criterion.",
  });

  const Card=({name, side, pts, setPts, color})=>(
    <div className="card">
      <div className="card-h">
        <span className="t" style={{display:"flex", alignItems:"center", gap:8}}>
          <span className="dot" style={{background:color}}/>{name}
        </span>
        <span className="disp" style={{fontWeight:700, fontSize:19}}>{pts.reduce((s,v)=>s+v,0)}<span style={{color:"var(--ink-soft)", fontSize:12, fontWeight:500}}> /12</span></span>
      </div>
      {RUBRIC.map((r,i)=>{
        const cell = side==="a"?r.a:r.b;
        return (
          <div key={r.crit} className={`crit ${hl===r.crit?"hl":""}`} onMouseEnter={()=>setHl(r.crit)} onMouseLeave={()=>setHl(null)}
            style={{gridTemplateColumns:"1fr 96px"}}>
            <div>
              <div style={{fontWeight:600, fontSize:12.5, display:"flex", gap:8, alignItems:"center", flexWrap:"wrap"}}>
                {r.crit}
                <CiteBtn onClick={()=>critEvidence(r, name, cell)}>src</CiteBtn>
                {r.clauseRef && side==="a" && <CiteBtn onClick={()=>openEvidence(clauseEvidence(cl51))}>clause {r.clauseRef}</CiteBtn>}
              </div>
              <div className="r">{cell.r}</div>
            </div>
            <div>
              <div className="pts" style={{color: pts[i]===2?"var(--risk-low)": pts[i]===1?"var(--risk-med)":"var(--risk-high)"}}>{pts[i]}/2</div>
              <input type="range" min="0" max="2" step="1" className="slider" value={pts[i]}
                aria-label={`${name} — ${r.crit} score`}
                onChange={e=>{ const v=Number(e.target.value); setPts(p=>p.map((x,j)=>j===i?v:x)); }}/>
            </div>
          </div>
        );
      })}
    </div>
  );

  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Bid comparison · Mode 3</div>
        <h1 className="pagetitle">Why This Vendor</h1>
        <p className="pagesub">Tender T-2091 — structural steel package. Drag any slider: the ranking and counterfactual recompute instantly, rule-based and deterministic — no LLM in the loop.</p>
      </header>

      <div className="card leader" key={cf.tie ? "tie" : cf.leader}>
        <Scale size={16} style={{color:"var(--accent)"}}/>
        {cf.tie ? (
          <span style={{fontSize:14}}>Tied at <b className="mono">{cf.totA}–{cf.totB}</b>. {cf.text}</span>
        ) : (
          <span style={{fontSize:14}}>
            <b>{cf.leaderName}</b> leads <b className="mono">{cf.leader==="a"?`${cf.totA}–${cf.totB}`:`${cf.totB}–${cf.totA}`}</b>.
            {cf.best && <> {cf.best.tieOnly ? <><b> {cf.runnerName}</b> would tie if <b>{cf.best.crit}</b> scored {cf.best.need} point{cf.best.need>1?"s":""} higher</>
              : <><b> {cf.runnerName}</b> would outrank {cf.leaderName} if <b>{cf.best.crit}</b> scored {cf.best.need} point{cf.best.need>1?"s":""} higher</>}
              {cf.best.clauseRef && <> — the gap traces to <button className="cite" onClick={()=>openEvidence(clauseEvidence(cl51))}><Link2 size={11}/>clause {cf.best.clauseRef}</button></>}.</>}
          </span>
        )}
      </div>

      <div style={{display:"grid", gridTemplateColumns:"1fr 1fr 250px", gap:16}}>
        <Card name={VENDOR_A} side="a" pts={ptsA} setPts={setPtsA} color={V_COLORS.a}/>
        <Card name={VENDOR_B} side="b" pts={ptsB} setPts={setPtsB} color={V_COLORS.b}/>
        <div className="card" style={{padding:"12px 8px", display:"flex", flexDirection:"column", alignItems:"center"}}>
          <div className="mono" style={{fontSize:10.5, letterSpacing:".1em", textTransform:"uppercase", color:"var(--ink-soft)", marginBottom:6}}>Criteria radar</div>
          <RadarChart ptsA={ptsA} ptsB={ptsB}/>
          <div className="legend" style={{marginTop:4}}>
            <span><span className="dot" style={{background:V_COLORS.a}}/>Apex</span>
            <span><span className="dot" style={{background:V_COLORS.b}}/>BlueRock</span>
          </div>
          <button className="btn" style={{marginTop:14}} onClick={()=>{setPtsA(RUBRIC.map(r=>r.a.pts)); setPtsB(RUBRIC.map(r=>r.b.pts));}}>
            <RotateCw size={13}/>Reset scores
          </button>
        </div>
      </div>
    </div>
  );
}

/* ================= SCREEN 4 — NEGOTIATION SIMULATOR ================= */

function SimulatorScreen({openEvidence}){
  const [step,setStep]=useState(-1);
  const [playing,setPlaying]=useState(false);
  const timer=useRef(null);
  const clause = CONTRACT.clauses.find(c=>c.ref==="3.4");
  const flagged = step>=3;

  const play=()=>{
    clearInterval(timer.current); stopSpeak(); setStep(-1); setPlaying(true);
    let i=-1;
    timer.current=setInterval(()=>{
      i+=1; setStep(i);
      if(TRANSCRIPT[i] && TRANSCRIPT[i].contradiction){
        speak("Contradiction detected. Vendor stated thirty days. Contract clause 3.4 specifies fifteen days net, without set-off.");
      }
      if(i>=TRANSCRIPT.length-1){ clearInterval(timer.current); setPlaying(false); }
    }, 1700);
  };
  useEffect(()=>()=>{ clearInterval(timer.current); stopSpeak(); },[]);

  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Demo feature · Mode 4</div>
        <h1 className="pagetitle">Vendor Negotiation Simulator</h1>
        <p className="pagesub">Scripted vendor audio, real pipeline: live transcription is cross-referenced against the grounded contract store from Mode 1. When a spoken claim contradicts a signed clause, it's flagged mid-call.</p>
      </header>
      <div style={{display:"flex", gap:10, marginBottom:16, alignItems:"center"}}>
        <button className="btn pri" onClick={play}><Play size={14}/>{step>=0?"Replay scripted call":"Play scripted call"}</button>
        <span className="mono" style={{fontSize:11, color:"var(--ink-soft)"}}>vendor audio: pre-scripted · STT + contradiction detection: real</span>
      </div>
      <div className="simwrap">
        <div className="card">
          <div className="card-h">
            <span className="t" style={{display:"flex", alignItems:"center", gap:10}}>
              Call — Apex Steelworks · PO-1042
              {playing && <span className="wave" aria-hidden="true">{[0,1,2,3,4,5].map(i=><i key={i} style={{animationDelay:`${i*0.12}s`}}/>)}</span>}
            </span>
            <span className="m">{playing ? "TRANSCRIBING" : step>=0 ? "CALL ENDED" : "READY"}</span>
          </div>
          <div style={{padding:"10px 16px", minHeight:250}}>
            {step<0 && <div style={{color:"var(--ink-soft)", fontSize:12.5, padding:"14px 0"}}>Press play — the transcript streams here as STT segments land.</div>}
            {TRANSCRIPT.slice(0, step+1).map((l,i)=>(
              <div key={i} className={`tline ${l.cls}`}>
                <span className="ts">{l.t}</span>
                <span className="who">{l.who.toUpperCase()}</span>
                <span style={{flex:1, lineHeight:1.5, fontSize:13}}>
                  {l.contradiction ? (<span>Yes, and as per our agreement, <mark>payment is due in 30 days</mark>, so there's plenty of buffer on your side.</span>) : l.text}
                </span>
              </div>
            ))}
          </div>
        </div>
        <div style={{display:"flex", flexDirection:"column", gap:16}}>
          {flagged ? (
            <div className="flagcard">
              <div style={{display:"flex", gap:8, alignItems:"center", marginBottom:8}}>
                <AlertTriangle size={16} style={{color:"var(--risk-high)"}}/>
                <span className="disp" style={{fontWeight:700, fontSize:14}}>Contradiction detected</span>
                <span className="mono" style={{fontSize:10.5, color:"var(--ink-soft)", marginLeft:"auto"}}>00:26</span>
              </div>
              <p style={{fontSize:13, lineHeight:1.55}}>
                Vendor stated <b>"payment is due in 30 days"</b> — contract clause 3.4 specifies <b>15 days</b> net, without set-off.
              </p>
              <div style={{marginTop:10}}>
                <CiteBtn onClick={()=>openEvidence(clauseEvidence(clause))}>clause 3.4 · p.4</CiteBtn>
              </div>
            </div>
          ) : (
            <div className="card" style={{padding:16, color:"var(--ink-soft)", fontSize:12.5}}>
              Contradiction monitor armed. Claims extracted from the transcript are checked against the grounded clause store in real time.
            </div>
          )}
          <div className="card">
            <div className="card-h"><span className="t">Grounded clause store</span><span className="m">{CONTRACT.file}</span></div>
            <div className="doc" style={{padding:"10px 14px"}}>
              {CONTRACT.clauses.filter(c=>["3.4","4.2","5.1"].includes(c.ref)).map(cl=>(
                <div key={cl.ref} className={`cl ${flagged && cl.ref==="3.4" ? "pulse" : ""}`}>
                  <span className="num">{cl.ref}</span>{cl.text}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ================= SCREEN 5 — COLLUSION GRAPH ================= */

const CLUSTER_COLORS = {0:"#9AA7A2", 1:"#B3362B", 2:"#C2860A"};

/* --- vendor registered locations (Chennai region, synthetic) --- */
const VENDOR_GEO = [
  { id:"Sharma Infra",       c:1, lat:13.0982, lng:80.1622, addr:"Plot 14, Ambattur Industrial Estate, Chennai" },
  { id:"Sharma Trading",     c:1, lat:13.0989, lng:80.1631, addr:"Plot 14, Ambattur Industrial Estate, Chennai", sharedAddr:true },
  { id:"GreenField Supplies",c:1, lat:13.0067, lng:80.2206, addr:"SIDCO Industrial Estate, Guindy, Chennai" },
  { id:"Orion Cement",       c:2, lat:12.9611, lng:80.2422, addr:"Perungudi Industrial Area, Chennai" },
  { id:"Polaris Cement",     c:2, lat:13.1032, lng:80.1927, addr:"Padi Industrial Estate, Chennai" },
  { id:"Apex Steelworks",    c:0, lat:12.9682, lng:79.9493, addr:"Sriperumbudur SIPCOT, Kancheepuram" },
  { id:"BlueRock Steel",     c:0, lat:12.8462, lng:79.9500, addr:"Oragadam Industrial Corridor" },
  { id:"Deccan Gypsum",      c:0, lat:13.0356, lng:80.1568, addr:"Porur, Chennai" },
  { id:"Coastal RMC",        c:0, lat:12.9165, lng:80.2409, addr:"OMR, Sholinganallur, Chennai" },
  { id:"Zenith Electricals", c:0, lat:13.0418, lng:80.2341, addr:"T. Nagar, Chennai" },
  { id:"Kaveri Aggregates",  c:0, lat:12.9089, lng:80.0952, addr:"Tambaram, Chennai" },
];

/* --- Leaflet loader (cdnjs) --- */
let _leafletP = null;
function loadLeaflet(){
  if (typeof window !== "undefined" && window.L) return Promise.resolve(window.L);
  if (_leafletP) return _leafletP;
  _leafletP = new Promise((resolve, reject)=>{
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css";
    document.head.appendChild(css);
    const s = document.createElement("script");
    s.src = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js";
    s.onload = ()=> resolve(window.L);
    s.onerror = ()=> reject(new Error("leaflet failed to load"));
    document.body.appendChild(s);
  });
  return _leafletP;
}

function CollusionMap({openEvidence}){
  const divRef = useRef(null);
  const mapRef = useRef(null);
  const [err, setErr] = useState(false);

  useEffect(()=>{
    let cancelled = false;
    loadLeaflet().then(L=>{
      if (cancelled || !divRef.current || mapRef.current) return;
      const map = L.map(divRef.current, { scrollWheelZoom:false }).setView([13.00, 80.12], 11);
      mapRef.current = map;
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        attribution: '&copy; OpenStreetMap contributors',
      }).addTo(map);

      const geoById = Object.fromEntries(VENDOR_GEO.map(v=>[v.id, v]));

      // collusion edges drawn on the map (only where both ends are geolocated)
      GRAPH.links.forEach(l=>{
        const a = geoById[l.source.id || l.source], b = geoById[l.target.id || l.target];
        if(!a || !b) return;
        const line = L.polyline([[a.lat,a.lng],[b.lat,b.lng]], { color:"#1F4E79", weight: l.w*1.6, opacity:.7 }).addTo(map);
        line.on("click", ()=> openEvidence({
          badge:"Source · Shared signal", title:`${a.id} ↔ ${b.id}`,
          source:"Synthetic bid dataset · tenders T-2088 / T-2091",
          quote:l.signal,
          kv:[ {k:"Signal type", v:l.kind}, {k:"Weight", v:`${l.w} / 3`} ],
          note:"Edge rendered geographically — both bidders' registered locations shown on the map.",
        }));
      });

      // shared-registration callout: dashed red circle around the co-located pair
      const shared = VENDOR_GEO.filter(v=>v.addr.startsWith("Plot 14"));
      if (shared.length > 1){
        L.circle([shared[0].lat, shared[0].lng], {
          radius: 420, color:"#B3362B", weight:1.5, dashArray:"5 5", fillColor:"#B3362B", fillOpacity:.08,
        }).addTo(map).bindTooltip("2 'competing' bidders · 1 registered address", {permanent:true, direction:"top", offset:[0,-14]});
      }

      // vendor markers
      VENDOR_GEO.forEach(v=>{
        const m = L.circleMarker([v.lat, v.lng], {
          radius: v.c ? 9 : 6,
          color: "#FFFFFF", weight: 2,
          fillColor: CLUSTER_COLORS[v.c], fillOpacity: 1,
        }).addTo(map);
        m.bindTooltip(v.id, {direction:"top", offset:[0,-8]});
        m.on("click", ()=> openEvidence({
          badge:"Source · Registration record", title:v.id,
          source:"Vendor master (synthetic) · business registration",
          quote:`Registered address: ${v.addr}`,
          kv:[
            {k:"Cluster", v: v.c===1 ? "A — Sharma group" : v.c===2 ? "B — cement pair" : "independent"},
            {k:"Lat / Lng", v:`${v.lat.toFixed(4)}, ${v.lng.toFixed(4)}`},
          ],
          note: v.sharedAddr ? "Registered at the same plot as another bidder on the same tender — a primary collusion signal." :
                v.c ? "Member of a flagged cluster — see graph view for the full signal set." :
                "No cross-bidder signals detected for this vendor.",
        }));
      });
    }).catch(()=> setErr(true));
    return ()=>{ cancelled = true; if(mapRef.current){ mapRef.current.remove(); mapRef.current=null; } };
  },[openEvidence]);

  if (err) return (
    <div style={{padding:24, fontSize:12.5, color:"var(--ink-soft)", lineHeight:1.6}}>
      Map library couldn't load in this preview. In the Vite build, Leaflet + OpenStreetMap renders here —
      the code path is identical.
    </div>
  );
  return <div ref={divRef} style={{height:430, width:"100%", borderRadius:"0 0 10px 10px"}} aria-label="Vendor registered locations map"/>;
}

function CollusionScreen({openEvidence}){
  const [pos,setPos]=useState(null);
  const [runId,setRunId]=useState(0);
  const [view,setView]=useState("graph");
  const W=640, H=430;

  const sim = useMemo(()=>{
    const nodes = GRAPH.nodes.map(n=>({...n}));
    const links = GRAPH.links.map(l=>({...l}));
    const s = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id(d=>d.id).distance(70).strength(0.9))
      .force("charge", d3.forceManyBody().strength(-160))
      .force("center", d3.forceCenter(W/2, H/2))
      .force("collide", d3.forceCollide(26))
      .stop();
    return {s, nodes, links};
  },[runId]);

  useEffect(()=>{
    let frame; let i=0;
    const step=()=>{
      for(let k=0;k<4;k++) sim.s.tick();
      i+=4;
      setPos({nodes:[...sim.nodes], links:[...sim.links]});
      if(i<300) frame=requestAnimationFrame(step);
    };
    step();
    return ()=>cancelAnimationFrame(frame);
  },[sim]);

  const edgeEvidence=(l)=> openEvidence({
    badge:"Source · Shared signal", title:`${l.source.id||l.source} ↔ ${l.target.id||l.target}`,
    source:"Synthetic bid dataset · tenders T-2088 / T-2091",
    quote:l.signal,
    kv:[ {k:"Signal type", v:l.kind}, {k:"Weight", v:`${l.w} / 3`} ],
    note:"Every edge cites the specific shared signal — the graph is auditable, not decorative.",
  });

  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Tender screening · Mode 5</div>
        <h1 className="pagetitle">Vendor Collusion Detection</h1>
        <p className="pagesub">Signals that shouldn't correlate across independent bidders — shared IPs, bank accounts, registration overlap, synchronized timing. Click any edge to see the exact shared signal.</p>
      </header>
      <div className="gwrap">
        <div className="card">
          <div className="card-h">
            <span style={{display:"flex", gap:4}}>
              <button className="btn" onClick={()=>setView("graph")}
                style={view==="graph"?{background:"var(--accent)",borderColor:"var(--accent)",color:"#fff"}:{}}>
                <Share2 size={13}/>Signal graph
              </button>
              <button className="btn" onClick={()=>setView("map")}
                style={view==="map"?{background:"var(--accent)",borderColor:"var(--accent)",color:"#fff"}:{}}>
                <MapPin size={13}/>Map — registered locations
              </button>
            </span>
            <span style={{display:"flex", gap:12, alignItems:"center"}}>
              <span className="legend">
                <span><span className="dot" style={{background:CLUSTER_COLORS[1]}}/>cluster A</span>
                <span><span className="dot" style={{background:CLUSTER_COLORS[2]}}/>cluster B</span>
                <span><span className="dot" style={{background:CLUSTER_COLORS[0]}}/>independent</span>
              </span>
              {view==="graph" && <button className="iconbtn" title="Re-run layout" onClick={()=>{setPos(null); setRunId(r=>r+1);}}><RotateCw size={14}/></button>}
            </span>
          </div>
          {view==="map" ? <CollusionMap openEvidence={openEvidence}/> : (
          <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{display:"block"}} role="img" aria-label="Vendor collusion relationship graph">
            {pos && pos.links.map((l,i)=>(
              <g key={i} style={{cursor:"pointer"}} onClick={()=>edgeEvidence(l)}>
                <line x1={l.source.x} y1={l.source.y} x2={l.target.x} y2={l.target.y} stroke="transparent" strokeWidth={14}/>
                <line x1={l.source.x} y1={l.source.y} x2={l.target.x} y2={l.target.y} stroke="var(--cite)" strokeOpacity={0.65} strokeWidth={l.w*1.6}/>
              </g>
            ))}
            {pos && pos.nodes.map(n=>(
              <g key={n.id} transform={`translate(${n.x},${n.y})`}>
                <circle r={n.c?11:7} fill={CLUSTER_COLORS[n.c]} stroke="var(--surface)" strokeWidth="2"/>
                <text y={n.c?-16:-12} textAnchor="middle" style={{fontFamily:"var(--font-mono)", fontSize:n.c?"10px":"8.5px", fill:n.c?"var(--ink)":"var(--ink-soft)", fontWeight:n.c?600:400}}>{n.id}</text>
              </g>
            ))}
          </svg>
          )}
        </div>
        <div style={{display:"flex", flexDirection:"column", gap:16}}>
          {GRAPH.clusters.map(c=>(
            <div className="card" key={c.id} style={{padding:16}}>
              <div style={{display:"flex", justifyContent:"space-between", alignItems:"baseline"}}>
                <span style={{fontWeight:600, fontSize:13}}>{c.label}</span>
                <span className="disp" style={{fontWeight:700, fontSize:22, color:"var(--risk-high)"}}>{c.score}</span>
              </div>
              <div className="mono" style={{fontSize:10.5, color:"var(--ink-soft)", marginBottom:8}}>COLLUSION SCORE / 100</div>
              <div style={{fontSize:12, color:"var(--ink-soft)", lineHeight:1.6}}>{c.members.join(" · ")}</div>
              <div style={{marginTop:10, display:"flex", gap:6, flexWrap:"wrap"}}>
                {GRAPH.links.filter(l=>c.members.includes(l.source.id||l.source)&&c.members.includes(l.target.id||l.target)).map((l,i)=>(
                  <CiteBtn key={i} onClick={()=>edgeEvidence(l)}>{l.kind}</CiteBtn>
                ))}
              </div>
            </div>
          ))}
          <div className="card" style={{padding:14, fontSize:12, color:"var(--ink-soft)", lineHeight:1.55}}>
            Louvain community detection over the weighted signal graph. Dataset contains deliberately planted clusters so detection runs on known-answer cases.
          </div>
        </div>
      </div>
    </div>
  );
}

/* ================= SCREEN 6 — AUDIT TRAIL ================= */

function AuditScreen(){
  const [q,setQ]=useState("");
  const rows = AUDIT.filter(r=> (r.type+r.ref+r.detail).toLowerCase().includes(q.toLowerCase()));
  return (
    <div>
      <header className="pagehead">
        <div className="eyebrow">Cross-cutting</div>
        <h1 className="pagetitle">Audit Trail</h1>
        <p className="pagesub">Every score, flag, and recommendation Meridian produces is logged with its source reference. An unexplained number is treated as a bug.</p>
      </header>
      <input value={q} onChange={e=>setQ(e.target.value)} placeholder="Filter log — try PO-1042, clause, collusion…"
        style={{fontFamily:"var(--font-mono)", fontSize:12, padding:"9px 13px", border:"1px solid var(--line)", borderRadius:7, width:340, marginBottom:14, background:"var(--surface)", color:"var(--ink)"}}/>
      <div className="card">
        <div className="audit-row" style={{color:"var(--ink-soft)", fontSize:10.5, letterSpacing:".08em"}}>
          <span>TIMESTAMP</span><span>TYPE</span><span>DETAIL</span><span>REF</span>
        </div>
        {rows.map((r,i)=>(
          <div className="audit-row" key={i}>
            <span style={{color:"var(--ink-soft)"}}>{r.ts}</span>
            <span style={{color:"var(--accent)", fontWeight:500}}>{r.type}</span>
            <span style={{fontFamily:"var(--font-body)", fontSize:12.5}}>{r.detail}</span>
            <span className="cite" style={{justifySelf:"start"}}>{r.ref}</span>
          </div>
        ))}
        {rows.length===0 && <div style={{padding:20, color:"var(--ink-soft)", fontSize:12.5}}>No entries match "{q}". Clear the filter to see the full log.</div>}
      </div>
    </div>
  );
}

/* ================= APP SHELL ================= */

const MODES = [
  { id:"dashboard", label:"Dashboard",         icon:LayoutDashboard, comp:DashboardScreen },
  { id:"risk",      label:"Contract Risk",     icon:FileText,  comp:RiskScreen },
  { id:"watchlist", label:"Ghost PO Watchlist",icon:Radar,     comp:WatchlistScreen },
  { id:"vendors",   label:"Why This Vendor",   icon:Scale,     comp:VendorScreen },
  { id:"simulator", label:"Call Simulator",    icon:PhoneCall, comp:SimulatorScreen },
  { id:"collusion", label:"Collusion Graph",   icon:Share2,    comp:CollusionScreen },
];

export default function MeridianApp(){
  const [mode,setMode]=useState("dashboard");
  const go=(m)=>{ setMode(m); setEvidence(null); stopSpeak(); };
  const [evidence,setEvidence]=useState(null);
  const Active = mode==="audit" ? AuditScreen : MODES.find(m=>m.id===mode).comp;
  return (
    <div className="mer-app">
      <style>{css}</style>
      <nav className="rail">
        <div className="rail-brand"><span className="tick"/><span className="name">MERIDIAN</span></div>
        <div className="rail-sec">Analyst modes</div>
        {MODES.map(m=>(
          <button key={m.id} className={`rail-item ${mode===m.id?"on":""}`} onClick={()=>go(m.id)}>
            <m.icon size={15}/>{m.label}
          </button>
        ))}
        <div className="rail-sec">System</div>
        <button className={`rail-item ${mode==="audit"?"on":""}`} onClick={()=>go("audit")}>
          <ScrollText size={15}/>Audit Trail
        </button>
        <div className="sim-badge"><b>SIMULATED DATASET</b><br/>Realistic synthetic data with planted known-answer cases. Architected for a live ERP feed.</div>
      </nav>
      <main className="main">
        <div className="canvas"><Active openEvidence={setEvidence} go={go}/></div>
        <EvidencePanel evidence={evidence} onClose={()=>setEvidence(null)} goAudit={()=>go("audit")}/>
      </main>
    </div>
  );
}
