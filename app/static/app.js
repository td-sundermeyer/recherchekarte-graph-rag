"use strict";
(function () {
  // ---- Konstanten ----
  const TYPE_STYLE = {
    unternehmen: { color: "#2563eb", shape: "ellipse", label: "Unternehmen" },
    marke: { color: "#ea580c", shape: "diamond", label: "Marke" },
    produkt: { color: "#059669", shape: "round-rectangle", label: "Produkt" },
    technologie: { color: "#c026a3", shape: "hexagon", label: "Technologie" },
    organisation: { color: "#7c3aed", shape: "octagon", label: "Organisation" },
    person_sonstiges: { color: "#6b7280", shape: "triangle", label: "Person / Sonstiges" },
  };
  const PRED = {
    gehoert_zu: "gehört zu", besitzt_beteiligung: "Beteiligung", liefert_an: "liefert an",
    kooperiert_mit: "kooperiert", nutzt_technologie: "nutzt", produziert: "produziert",
    konkurriert_mit: "konkurriert", sonstiges: "sonstiges",
  };
  const STATUS = {
    belegt: { label: "belegt", edge: "#374151", dashed: false, note: "Zitat steht wörtlich in der Quelle" },
    belegt_unscharf: { label: "belegt (unscharf)", edge: "#d99a06", dashed: false, note: "Zitat nur sinngemäß in der Quelle gefunden" },
    unbelegt: { label: "unbelegt", edge: "#b4bac4", dashed: true, note: "Kein passendes Zitat in der Quelle" },
  };
  // Farben der Karte (Cytoscape kennt keine CSS-Variablen), je Modus
  const THEME = {
    light: { acc: "#4f46e5", track: "#d3d6e0", label: "#1f2430", outline: "#f4f5f8", nodeBorder: "#ffffff", edgeTxt: "#374151", edgeBg: "#ffffff",
      eBel: "#374151", eUns: "#d99a06", eNo: "#b4bac4", grey: "#6b7280", bad: "#b42318", badLine: "#d92d20", bundleBg: "#aab1bd", bundleBd: "#6b7280",
      bundleTx: "#4b5563", bundleOpen: "#e5e7eb", bedge: "#b8beca", greyFill: "#a3aab7" },
    dark: { acc: "#8f98ff", track: "#3a4257", label: "#e8ebf2", outline: "#0b0e14", nodeBorder: "#0b0e14", edgeTxt: "#d5dbe6", edgeBg: "#181d27",
      eBel: "#cbd5e1", eUns: "#f2b84b", eNo: "#667085", grey: "#98a2b3", bad: "#ff8f85", badLine: "#ff6b5e", bundleBg: "#3a4357", bundleBd: "#8e98aa",
      bundleTx: "#d5dbe6", bundleOpen: "#2a3142", bedge: "#4a5367", greyFill: "#5a6478" },
  };
  const THEME_KEY = "rk_theme";
  const theme = () => (document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light");
  let P = THEME.light;
  const EXAMPLES = [
    "Welche Kunden hat TSMC und wer konkurriert mit TSMC in der Chipfertigung?",
    "Welche Zulieferer liefern Bildsensoren an Sony, Canon und Nikon?",
    "Mit welchen Unternehmen kooperiert Siemens Energy?",
  ];
  // Stationen der Pipeline in der Reihenfolge, in der app/pipeline.py sie meldet (Namen zusammenführen vor Kanten prüfen)
  const STATIONS = [
    { name: "Suche", desc: "Die KI formuliert Suchanfragen, die Suchmaschine liefert Treffer." },
    { name: "Seiten laden", desc: "Die Fundstellen werden abgerufen. Seiten hinter Paywalls fallen weg." },
    { name: "Abschnitte", desc: "Die Texte werden in Abschnitte geteilt, die zur Frage passen." },
    { name: "Extraktion", desc: "Die KI liest jeden Abschnitt und notiert Beziehungen mit Zitat." },
    { name: "Zitat-Gate", desc: "Steht das Zitat wörtlich in der Quelle?" },
    { name: "Namen zusammenführen", desc: "Verschiedene Schreibweisen derselben Firma werden vereint." },
    { name: "Inhalt prüfen", desc: "Eine zweite KI prüft, ob das Zitat die Beziehung wirklich trägt." },
    { name: "Karte", desc: "Das Netz wird aufgebaut und angezeigt." },
  ];
  const isPresent = () => document.documentElement.classList.contains("present");
  const MODE_LABEL = { rag: "Textstellen suchen", graph: "Dem Netz folgen" };
  const MODE_TECH = { rag: "RAG", graph: "Graph" };
  // Rohbegriffe aus den Beziehungstypen, die nie im Antworttext stehen sollen
  const RAW_PRED = { besitzt_beteiligung: "ist beteiligt an", liefert_an: "liefert an", gehoert_zu: "gehört zu", kooperiert_mit: "kooperiert mit",
    nutzt_technologie: "nutzt", konkurriert_mit: "konkurriert mit", produziert: "produziert", sonstiges: "steht in Beziehung zu" };
  const DECISION_LABEL = { bestaetigt: "bestätigt", verworfen: "verworfen" };
  // Ausformulierte Prädikate: Subjekt, Verb, Objekt
  const PRED_VERB = {
    gehoert_zu: "gehört zu", besitzt_beteiligung: "ist beteiligt an", liefert_an: "liefert an", kooperiert_mit: "kooperiert mit",
    nutzt_technologie: "nutzt", produziert: "produziert", konkurriert_mit: "konkurriert mit", sonstiges: "steht in Beziehung zu",
  };
  const PLUR_TYPE = { unternehmen: "Firmen", marke: "Marken", produkt: "Produkte", technologie: "Technologien", organisation: "Organisationen", person_sonstiges: "Sonstige" };
  const GROUP_LABEL = {
    bezieht_von: "Bezieht von", liefert_an: "Liefert an", beteiligt_an: "Beteiligt an", beteiligte: "Beteiligte", gehoert_zu: "Gehört zu",
    toechter: "Töchter", kooperiert_mit: "Kooperiert mit", konkurrenten: "Konkurrenten", nutzt: "Nutzt", produziert: "Produziert",
    hergestellt_von: "Hergestellt von", genutzt_von: "Genutzt von", sonstiges: "Weitere Verbindungen",
  };
  const GROUP_ORDER = ["bezieht_von", "liefert_an", "beteiligt_an", "beteiligte", "gehoert_zu", "toechter", "kooperiert_mit", "konkurrenten", "nutzt",
    "produziert", "hergestellt_von", "genutzt_von", "sonstiges"];
  const TIME_LABEL = { aktuell: "aktuell", historisch: "früher" };
  const LEGEND_KEY = "rk_legend_open";
  // Gate 2: inhaltliche KI-Prüfung je Kante (zweite Plakette neben dem wörtlichen Belegstatus)
  const G2 = {
    traegt: { label: "Inhalt trägt", cls: "g2-ok", short: "trägt" },
    teilweise: { label: "Inhalt trägt teilweise", cls: "g2-mid", short: "trägt teilweise" },
    traegt_nicht: { label: "Inhalt trägt nicht", cls: "g2-bad", short: "trägt nicht" },
  };
  const G2_ISSUE = { praedikat: "Prädikat passt nicht", richtung: "Richtung vertauscht", zeitbezug: "Zeitbezug unsicher",
    spekulation: "nur Vermutung", entitaet: "falsche Firma", nicht_ausgesagt: "nicht ausgesagt" };
  const G2_INFO = "Eine zweite, KI-basierte Prüfung (Modell nano) liest das Zitat und beurteilt, ob es die Beziehung inhaltlich wirklich sagt. "
    + "Sie kann sich irren. Die harte Prüfung bleibt das wörtliche Zitat in der Quelle. Bitte selbst kontrollieren.";
  let ACC = "#4f46e5", TRACK = "#d3d6e0";
  const STORY_MS = 2600;

  // ---- Zustand ----
  const S = { id: null, data: null, cy: null, mode: "graph", view: "reliable", peek: new Set(), peekN: new Set(), delRow: null, poll: null, busyAsk: false, latest: [], chunks: new Map(),
    hidden: { type: new Set(), pred: new Set(), status: new Set() }, hideRej: false, hideIso: true,
    focus: null, extending: null, mm: "new", flow: null, deg: new Map(), extIds: new Set(), pulseT: null,
    core: true, revealed: new Set(), openB: new Set(), comps: [], compOf: new Map(), bundles: new Map(), bundleOf: new Map(), inq: new Set(),
    entRel: new Map(), beleg: "overview", sugg: null, suggFor: null,
    time: "all", progShown: false, prog: null, extRun: null, runId: null, relsOf: new Map(), lastReq: null, opener: null,
    story: null, surp: null, surpFor: null, surpCache: new Map(), countUp: false, firmsOnly: false, verifying: false };
  try { S.firmsOnly = localStorage.getItem("rk_firms") === "1"; } catch (_) { /* Speicher nicht verfügbar */ }
  function syncPalette() {
    P = THEME[theme()];
    ACC = P.acc; TRACK = P.track;
    STATUS.belegt.edge = P.eBel; STATUS.belegt_unscharf.edge = P.eUns; STATUS.unbelegt.edge = P.eNo;
  }
  syncPalette();
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const plural = (n, one, many) => n + " " + (n === 1 ? one : many);

  // ---- Hilfsfunktionen ----
  const $ = (id) => document.getElementById(id);
  function el(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) {
      if (kid === null || kid === undefined || kid === false) continue;
      n.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
    }
    return n;
  }
  function svgIcon(path, size) {
    const ns = "http://www.w3.org/2000/svg";
    const s = document.createElementNS(ns, "svg");
    s.setAttribute("viewBox", "0 0 48 48"); s.setAttribute("width", size || 40); s.setAttribute("height", size || 40);
    s.setAttribute("aria-hidden", "true");
    const g = document.createElementNS(ns, "g");
    g.setAttribute("fill", "none"); g.setAttribute("stroke", "currentColor"); g.setAttribute("stroke-width", "2"); g.setAttribute("stroke-linecap", "round");
    for (const d of path) { const p = document.createElementNS(ns, "path"); p.setAttribute("d", d); g.append(p); }
    s.append(g);
    return s;
  }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
  function announce(msg) {
    const l = $("live");
    if (!l) return;
    l.textContent = "";
    setTimeout(() => { l.textContent = msg; }, 60);
  }
  // action: { label, fn } zeigt einen Knopf im Toast (z. B. "Öffnen", "Erneut versuchen")
  function toast(msg, kind, action) {
    const t = $("toast");
    t.className = "toast" + (kind === "ok" ? " ok" : "");
    clear(t);
    t.append(el("span", { class: "toast-msg", text: msg }));
    if (action) t.append(el("button", { type: "button", class: "btn small toast-act", text: action.label, onclick: () => { t.hidden = true; action.fn(); } }));
    t.hidden = false;
    announce(msg);
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { t.hidden = true; }, action ? 15000 : 7000);
  }
  // Übersetzt bekannte technische Fehler in verständliches Deutsch. Akzeptiert Error (mit status) oder Text.
  function friendlyError(e) {
    const raw = typeof e === "string" ? e : (e && e.message) || "";
    const status = e && typeof e === "object" ? e.status : undefined;
    const low = raw.toLowerCase();
    if (/nicht fertig/.test(low)) return cut(raw, 160);
    if (status === 401 && /anmeldung erforderlich/.test(low)) return "Die Anmeldung ist abgelaufen. Bitte die Seite neu laden.";
    if (status === 401 || /^401/.test(raw.trim()) || /incorrect api key|invalid_api_key/.test(low)) return "Der OpenAI-Schlüssel ist ungültig oder abgelaufen. Bitte in Coolify erneuern.";
    if (status === 402 || /gesamtbudget|kostenlimit|kostenbremse/.test(low)) return "Das Kostenlimit ist erreicht.";
    if (status === 409 || /läuft bereits/.test(low)) return "Es läuft bereits eine Recherche. Bitte kurz warten.";
    if (/keine quelle ladbar/.test(low)) return "Keine der gefundenen Seiten ließ sich laden. Versuche andere Begriffe oder gib eigene URLs ein.";
    if ((e && e.network) || /nicht erreichbar|failed to fetch|fetch failed|networkerror|load failed/.test(low)) return "Keine Verbindung zum Server.";
    return cut(raw || "Unbekannter Fehler", 160);
  }
  window.__friendlyError = friendlyError; // Debug-Referenz für den E2E-Test
  async function api(path, opts) {
    let res;
    try { res = await fetch(path, opts); } catch (e) { const er = new Error("Server nicht erreichbar"); er.network = true; throw er; }
    if (!res.ok) {
      let msg = res.status + " " + res.statusText;
      try {
        const j = await res.json();
        if (j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
      } catch (_) { /* kein JSON */ }
      const er = new Error(msg); er.status = res.status; throw er;
    }
    return res.json();
  }
  function post(path, body) {
    return api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  }
  function parseDate(s) {
    if (!s) return null;
    const hasTz = /[zZ]|[+-]\d\d:?\d\d$/.test(s);
    const d = new Date(/T/.test(s) && !hasTz ? s + "Z" : s);
    return isNaN(d) ? null : d;
  }
  function fmtDate(s, withTime) {
    const d = parseDate(s);
    if (!d) return s || "";
    const dateOnly = !/T|\d:\d/.test(s);
    if (dateOnly || withTime === false) return d.toLocaleDateString("de-DE");
    return d.toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" });
  }
  function cents(usd) { return usd === null || usd === undefined ? "-" : (usd * 100).toFixed(2) + " ct"; }
  // Text-Fragment-Link: öffnet die Quelle und markiert das Zitat (Chrome, Edge, Safari). Reine Funktion.
  const QUOTE_TIP = "Öffnet die Quelle und markiert das Zitat (Chrome, Edge, Safari)";
  const firstWords = (t, n) => String(t || "").split(/\s+/).filter(Boolean).slice(0, n).join(" ");
  function quoteLink(url, quote) {
    url = String(url || "");
    if (!/^https?:\/\//i.test(url)) return url;
    const base = url.split("#")[0];
    const enc = (t) => encodeURIComponent(t).replace(/[-!'()*]/g, (c) => "%" + c.charCodeAt(0).toString(16).toUpperCase());
    const edge = /^[\s"'„“”‚‘’«»‹›.…]+|[\s"'„“”‚‘’«»‹›.…]+$/g;
    // Auslassungen im Zitat trennen das Zitat in Stücke, die einzeln nicht in einem Block stehen: das längste Stück nehmen
    const parts = String(quote || "").replace(/\s+/g, " ").split(/\s*(?:\[\s*(?:…|\.\.\.)\s*\]|…|\.{3})\s*/).map((x) => x.replace(edge, "")).filter(Boolean);
    if (!parts.length) return url;
    const text = parts.reduce((a, b) => (b.split(" ").length > a.split(" ").length ? b : a));
    const w = text.split(" ");
    let frag;
    if (w.length <= 10) frag = enc(text);
    else frag = enc(w.slice(0, 7).join(" ")) + "," + enc(w.slice(-4).join(" "));
    return base + "#:~:text=" + frag;
  }
  window.__quoteLink = quoteLink; // Debug-Referenz für den E2E-Test
  function cut(s, n) { s = (s || "").replace(/\s+/g, " "); return s.length > n ? s.slice(0, n - 1) + "…" : s; }
  function predLabel(p) { return PRED[p] || p || ""; }
  // Belegstärke: Anzahl unabhängiger Quellen-Domains der Evidenzen
  function domSet(r) { return new Set((r.evidences || []).map((e) => domainOf(e.source_url)).filter(Boolean)); }
  const domCount = (r) => domSet(r).size;
  // Kantendicke: 1 Domain dünn, 2 mittel, 3 und mehr dick (höchstens etwa das Doppelte)
  function edgeW(r) {
    const n = domCount(r), base = r.status === "unbelegt" ? 1.5 : 1.8;
    return +(base * (n >= 3 ? 1.85 : n === 2 ? 1.4 : 1) + (r.user_decision === "bestaetigt" ? 1.2 : 0)).toFixed(2);
  }
  function badge(status) {
    return el("span", { class: "badge " + status, text: (STATUS[status] || { label: status }).label });
  }
  function domainOf(url) {
    try { return new URL(url).hostname.replace(/^www\./, ""); } catch (_) { return ""; }
  }
  const verdictOf = (r) => (r && G2[r.verify_verdict] ? r.verify_verdict : null);
  function g2Badge(r, short) {
    const v = verdictOf(r);
    if (!v) return null;
    return el("span", { class: "badge g2 " + G2[v].cls, text: short ? G2[v].short : G2[v].label, title: "KI-Prüfung (nano): " + G2[v].label });
  }
  // Belegstärke aus der Zahl unabhängiger Quellen-Domains
  function strengthOf(r) {
    const n = domCount(r), urls = new Set((r.evidences || []).map((e) => e.source_url)).size;
    if (n >= 2) return { n, cls: "str-hi", text: "unabhängig bestätigt · " + n + " Domains" };
    if (n === 1 && urls >= 2) return { n, cls: "str-mid", text: "mehrere Artikel derselben Seite" };
    return { n, cls: "str-lo", text: n === 1 ? "1 Quelle" : "keine Quelle" };
  }
  const sleep = (ms) => new Promise((res) => setTimeout(res, ms));
  // Zählt eine ganze Zahl einmalig kurz hoch (ohne Animation sofort Endwert)
  function countTo(node, target, suffix, ms) {
    if (reduced() || target < 2) return;
    const t0 = performance.now();
    node.nodeValue = "0" + suffix;
    const step = (t) => {
      const p = Math.min(1, (t - t0) / ms), q = 1 - Math.pow(1 - p, 3);
      node.nodeValue = Math.round(target * q) + suffix;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  const narrow = () => window.matchMedia("(max-width: 1100px)").matches;
  const mobile = () => window.matchMedia("(max-width: 760px)").matches;

  // ---- Schubladen und Overlays ----
  function syncScrim() { $("scrim").hidden = !($("right").classList.contains("open") || $("left").classList.contains("open")); }
  function openDrawer() { if (narrow()) { $("right").classList.add("open"); syncScrim(); } }
  function closeDrawers() { $("right").classList.remove("open"); $("left").classList.remove("open"); syncScrim(); }
  const canExtend = () => !!(S.data && S.data.investigation.status === "fertig" && !S.extending);
  function setModalMode(mode) {
    S.mm = mode === "extend" && canExtend() ? "extend" : "new";
    for (const b of document.querySelectorAll("#modal-mode .seg-btn")) { b.classList.toggle("active", b.dataset.mm === S.mm); b.setAttribute("aria-pressed", String(b.dataset.mm === S.mm)); }
    $("modal-title").textContent = S.mm === "extend" ? "Zur Karte hinzufügen" : "Neue Recherche";
    $("start-btn").textContent = S.mm === "extend" ? "Zur Karte hinzufügen" : "Recherche starten";
    $("depth-cards").hidden = S.mm === "extend";
    $("extend-note").hidden = S.mm !== "extend";
  }
  // Overlays: Hintergrund sperren (inert), Fokus hinein und beim Schließen zum Auslöser zurück
  function openOverlay(id, focusEl) {
    if ($(id).hidden) S.opener = document.activeElement;
    $(id).hidden = false;
    $("app").inert = true;
    focusEl.focus();
  }
  function closeOverlay(id, fallback) {
    $(id).hidden = true;
    $("app").inert = false;
    const o = S.opener; S.opener = null;
    const ok = o && o !== document.body && o.isConnected && typeof o.focus === "function" && o.getClientRects().length > 0;
    (ok ? o : fallback).focus();
  }
  function trapTab(ev, root) {
    if (ev.key !== "Tab") return;
    const f = [...root.querySelectorAll('button, [href], input, textarea, select, summary, [tabindex]:not([tabindex="-1"])')]
      .filter((x) => !x.disabled && x.getClientRects().length > 0);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1], cur = document.activeElement;
    if (!root.contains(cur)) { ev.preventDefault(); first.focus(); }
    else if (ev.shiftKey && cur === first) { ev.preventDefault(); last.focus(); }
    else if (!ev.shiftKey && cur === last) { ev.preventDefault(); first.focus(); }
  }
  function openModal(prefill, opts) {
    $("new-error").hidden = true;
    if (typeof prefill === "string") $("nq").value = prefill;
    $("modal-mode").hidden = !canExtend();
    setModalMode(opts && opts.extend ? "extend" : "new");
    openOverlay("modal", $("nq"));
  }
  function closeModal() { closeOverlay("modal", $("new-btn")); }
  function closeFilter() { $("filter-pop").hidden = true; $("filter-btn").setAttribute("aria-expanded", "false"); }

  // ---- Liste ----
  async function loadList() {
    try {
      const rows = await api("/api/investigations");
      const ul = $("inv-list");
      clear(ul);
      if (!rows.length) ul.append(el("li", { class: "empty-li small-text", text: "Noch keine Untersuchungen." }));
      for (const r of rows) {
        const running = r.status === "laeuft", failed = r.status === "fehler";
        const meta = [fmtDate(r.created_at, false), running ? "läuft" : failed ? "Fehler" : r.n_relations + " Kanten", cents(r.cost_usd)];
        const trash = svgEl("svg", { viewBox: "0 0 20 20", width: 15, height: 15, "aria-hidden": "true" },
          svgEl("path", { d: "M4 6h12M8 6V4h4v2M6 6l.7 10h6.6L14 6M8.5 9v4.5M11.5 9v4.5", fill: "none", stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round", "stroke-linejoin": "round" }));
        const li = el("li", { class: r.id === S.id ? "active" : "" },
          el("button", { type: "button", class: "inv-main", title: r.question, onclick: () => { closeDrawers(); openFromList(r); } },
            el("span", { class: "q", text: r.question }),
            el("span", { class: "meta" }, running || failed ? el("i", { class: "sdot " + r.status }) : null, meta.join(" · "))),
          el("button", { type: "button", class: "btn ghost icon inv-del", "aria-label": "Untersuchung „" + cut(r.question, 40) + "“ löschen", title: "Untersuchung löschen",
            onclick: (ev) => { ev.stopPropagation(); askDelete(r); } }, trash));
        ul.append(li);
      }
    } catch (e) { toast("Die Liste ließ sich nicht laden. " + friendlyError(e), null, { label: "Erneut versuchen", fn: loadList }); }
    try {
      const c = await api("/api/costs");
      $("total-cost").textContent = "Gesamt " + (c.total_usd * 100).toFixed(2) + " ct";
      $("total-cost").title = c.total_usd.toFixed(4) + " USD";
    } catch (_) { /* nicht kritisch */ }
  }
  // ---- Untersuchung löschen ----
  function askDelete(r) {
    S.delRow = r;
    $("del-text").textContent = "Untersuchung „" + cut(r.question, 90) + "“ löschen? Das lässt sich nicht rückgängig machen.";
    $("del-error").hidden = true; $("del-ok").disabled = false;
    openOverlay("del-modal", $("del-cancel"));
  }
  function closeDel() { S.delRow = null; closeOverlay("del-modal", $("new-btn")); }
  function deleteError(e) {
    if (e && e.status === 409) return "Diese Untersuchung läuft noch. Sie lässt sich löschen, sobald sie fertig ist.";
    if (e && e.status === 404) return "Diese Untersuchung gibt es nicht mehr. Die Liste wird aktualisiert.";
    if (e && e.status === 405) return "Der Server unterstützt das Löschen noch nicht.";
    return "Das Löschen hat nicht geklappt. " + friendlyError(e);
  }
  async function confirmDelete() {
    const r = S.delRow;
    if (!r) return;
    $("del-ok").disabled = true; $("del-error").hidden = true;
    try {
      let res;
      try { res = await fetch("/api/investigations/" + r.id, { method: "DELETE" }); } catch (_) { const er = new Error("Server nicht erreichbar"); er.network = true; throw er; }
      if (!res.ok && res.status !== 204) {
        let msg = res.status + " " + res.statusText;
        try { const j = await res.json(); if (j.detail && typeof j.detail === "string") msg = j.detail; } catch (_) { /* kein JSON */ }
        const er = new Error(msg); er.status = res.status; throw er;
      }
      closeDel();
      S.surpCache.delete(r.id);
      if (S.id === r.id) showStart();
      await loadList();
      toast("Untersuchung gelöscht", "ok");
    } catch (e) {
      const m = $("del-error");
      m.textContent = deleteError(e); m.hidden = false;
      if (e && e.status === 404) loadList();
      $("del-ok").disabled = false;
    }
  }
  // Zurück zur Startseite, ohne Untersuchung
  function showStart() {
    stopStory(true); stopFlow(); clearTimeout(S.pulseT); hideTip(); closeBrief(true);
    if (S.cy) { S.cy.destroy(); S.cy = null; }
    window.__cy = null;
    S.id = null; S.data = null; S.latest = []; S.focus = null; S.extending = null; S.peek = new Set(); S.peekN = new Set();
    $("progress").hidden = true; S.progShown = false; $("focus-chip").hidden = true; $("connect-bar").hidden = true;
    for (const id of ["brief-btn", "filter-wrap", "export-wrap", "connect-btn", "time-wrap", "view-wrap", "firm-btn", "verify-hint", "head-steps", "core-row", "metrics", "search-box", "legend-box", "zoom-box", "extend-err"]) $(id).hidden = true;
    $("head-q").textContent = "Keine Untersuchung geöffnet"; $("head-q").title = ""; $("head-sub").textContent = "";
    document.title = "Recherchekarte";
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    for (const id of ["answers", "followups", "history", "quellen", "ask-scope"]) clear($(id));
    $("ask-status").textContent = ""; syncModeCompact();
    const e = $("empty"); e.dataset.kind = ""; e.classList.remove("hint");
    renderEmptyStart();
    resetBeleg(); switchTab("beleg");
  }
  function openFromList(r) {
    if (r.status === "laeuft" && S.extRun && S.extRun.id === r.id) { openInvestigation(r.id); return; }  // laufende Erweiterung: Karte öffnen
    if (r.status === "laeuft") { progReset(); showProgress("laeuft", r.step || ""); pollStatus(r.id, true); return; }
    openInvestigation(r.id);
  }

  // ---- Neue Recherche ----
  async function startNew(ev) {
    ev.preventDefault();
    const question = $("nq").value.trim();
    const err = $("new-error");
    err.hidden = true;
    if (!question) { err.textContent = "Bitte eine Frage eingeben."; err.hidden = false; $("nq").focus(); return; }
    const n = parseInt($("nn").value, 10);
    const urls = $("nu").value.split("\n").map((x) => x.trim()).filter(Boolean);
    const body = { question, n_sources: isNaN(n) ? 10 : n, urls };
    const depth = document.querySelector("input[name=depth]:checked");
    const depthN = depth && depth.value === "3" ? 3 : 1;
    if (!(S.mm === "extend" && canExtend())) body.depth = depthN;
    $("start-btn").disabled = true;
    try {
      if (S.mm === "extend" && canExtend()) {
        const id = S.id;
        S.lastReq = { kind: "extend", id, body };
        await post("/api/investigations/" + id + "/extend", body);
        closeModal();
        beginExtend(id);
        return;
      }
      S.lastReq = { kind: "new", body };
      const r = await post("/api/investigations", body);
      closeModal();
      progReset(); S.prog.depth = depthN;
      showProgress("laeuft", "Gestartet", { depth: depthN });
      pollStatus(r.id);
      loadList();
    } catch (e) {
      err.textContent = friendlyError(e); err.hidden = false;
      $("start-btn").disabled = false;
    }
  }

  // ---- Fortschritt: Prozent aus den Schritt-Texten, Restzeit aus bisheriger Dauer ----
  function pctOf(step) {
    const s = String(step || "");
    const m = /Extraktion\s+(\d+)\s*\/\s*(\d+)/i.exec(s);
    if (m) { const t = Number(m[2]); return t > 0 ? 40 + 50 * Math.min(1, Number(m[1]) / t) : 40; }
    if (/starte Extraktion/i.test(s)) return 40;
    if (/Lückenprüfung/i.test(s)) return 90;
    if (/Zitat-Gate/i.test(s)) return 91;
    if (/Namen zusammen/i.test(s)) return 93;
    if (/Kanten prüfen/i.test(s)) return 96;
    if (/Speicher|Ergebnisse einf/i.test(s)) return 91;
    if (/Chunk|Abschnitt/i.test(s)) return 35;
    if (/Quellen geladen/i.test(s)) return 30;
    if (/lade Seiten|URLs/i.test(s)) return 10;
    if (/Suche/i.test(s)) return 5;
    if (/Gestartet|startet/i.test(s)) return 2;
    return null;  // unbekannt: bisherigen Wert behalten
  }
  // Schritt-Text -> Station (Schlüsselwörter, unbekannte Texte: null = Station bleibt). Reihenfolge der Prüfungen ist wichtig.
  function stationOf(t) {
    const s = String(t || "");
    if (/^Suche/i.test(s)) return 0;  // Suchanfragen können beliebige Wörter enthalten
    if (/Zitat-Gate/i.test(s)) return 4;
    if (/Ergebnisse einf/i.test(s)) return 4;
    if (/Namen zusammen/i.test(s)) return 5;
    if (/Kanten prüfen/i.test(s)) return 6;
    if (/Lückenprüfung|starte Extraktion|^Extraktion/i.test(s)) return 3;
    if (/Chunk|Abschnitt/i.test(s)) return 2;
    if (/Quellen geladen|lade Seiten|URLs/i.test(s)) return 1;
    if (/Suche|Gestartet|startet/i.test(s)) return 0;
    return null;
  }
  // Klartext und Zahlen aus dem Schritt-Text; facts sammelt die bisherigen Zahlen der laufenden Recherche
  function plainStep(t, facts) {
    const s = String(t || ""); let m;
    if ((m = /^Suche über SearXNG \((\d+) Treffer/i.exec(s))) return "Suche läuft, gesucht werden " + m[1] + " Treffer";
    if ((m = /^Suche:\s*(.+)$/i.exec(s))) return "Suchanfragen: " + m[1].split(" | ").join(" · ");
    if ((m = /^(\d+) URLs, lade Seiten/i.exec(s))) { facts.urls = Number(m[1]); return m[1] + " Seiten werden geladen"; }
    if ((m = /^(\d+) von (\d+) Quellen geladen/i.exec(s))) { facts.loaded = Number(m[1]); facts.of = Number(m[2]); return m[1] + " von " + m[2] + " Seiten geladen"; }
    if ((m = /^(\d+) Chunks nach Vorfilter/i.exec(s))) { facts.sel = Number(m[1]); return m[1] + " passende Abschnitte gehen in die Extraktion"; }
    if ((m = /^(\d+) Chunks$/i.exec(s))) { facts.chunks = Number(m[1]); return m[1] + " Abschnitte gebildet, Relevanz wird geprüft"; }
    if ((m = /^Extraktion\s+(\d+)\s*\/\s*(\d+)/i.exec(s))) { facts.ext = m[1] + " von " + m[2]; return m[1] + " von " + m[2] + " Abschnitten gelesen"; }
    if ((m = /^Lückenprüfung:\s*(\d+)/i.exec(s))) return m[1] + " Abschnitte werden noch einmal gezielt gelesen";
    if ((m = /^Zitat-Gate:\s*(\d+) von (\d+)/i.exec(s))) { facts.gate = m[1] + " von " + m[2]; return m[1] + " von " + m[2] + " Zitaten stehen in der Quelle"; }
    if (/Ergebnisse einf/i.test(s)) return "Ergebnisse werden gespeichert";
    if (/Namen zusammen/i.test(s)) return "Schreibweisen derselben Firma werden zusammengeführt";
    if (/Kanten prüfen/i.test(s)) return "Zweite KI-Prüfung: trägt jedes Zitat seine Beziehung?";
    if (/^Gestartet/i.test(s)) return "Recherche startet";
    return s || "…";
  }
  function factChips(f) {
    const out = [];
    if (f.loaded !== undefined) out.push(["Seiten geladen", f.loaded + " von " + f.of]);
    if (f.chunks !== undefined) out.push(["Abschnitte", String(f.chunks)]);
    if (f.sel !== undefined) out.push(["relevant", String(f.sel)]);
    if (f.ext !== undefined) out.push(["gelesen", f.ext]);
    if (f.gate !== undefined) out.push(["Zitate belegt", f.gate]);
    return out;
  }
  const LABEL_RE = /^Lieferanten, Kunden und Beteiligungen von .*?(?:: |$)/;
  function fmtEta(sec) {
    if (sec < 60) return "ca. " + Math.max(5, Math.round(sec / 5) * 5) + " s";
    return "ca. " + Math.max(1, Math.round(sec / 60)) + " min";
  }
  function progReset() { S.prog = { t0: Date.now(), p0: null, pct: 0, eta: null, stage: -1, depth: 1, round: 0, rpct: 0, st: -1, facts: {} }; }
  const ROUND_RE = /Runde\s+(\d+)\s+von\s+(\d+)\s*:?\s*/i;
  function etaText(pr, pct) {
    if (pct < 15) return "Restzeit wird geschätzt";
    const elapsed = (Date.now() - pr.t0) / 1000, gained = pct - (pr.p0 || 0);
    if (elapsed < 3 || gained < 5) return "";
    const est = (100 - pct) / (gained / elapsed);
    pr.eta = pr.eta === null ? est : pr.eta * 0.6 + est * 0.4;  // glätten, damit die Anzeige nicht springt
    return "noch " + fmtEta(pr.eta);
  }
  function renderProgressError(p, text, ext, opt) {
    p.dataset.mode = "err"; p._r = null; clear(p);
    const retry = !!(opt && opt.retry);
    const msg = friendlyError(text);
    p.append(el("div", { class: "progress-card error", role: "alert" },
      el("h3", { text: ext ? "Erweiterung fehlgeschlagen" : "Recherche fehlgeschlagen" }),
      el("div", { class: "muted small-text", text: ext ? "Die Karte blieb unverändert." : "Die Pipeline wurde abgebrochen." }),
      el("div", { class: "step-raw", text: msg }),
      el("div", { class: "prog-actions" },
        retry ? el("button", { type: "button", class: "btn primary", text: "Erneut versuchen", onclick: retryLast }) : null,
        el("button", { type: "button", class: "btn", text: "Schließen", onclick: () => { p.hidden = true; S.progShown = false; } }))));
    announce((ext ? "Erweiterung fehlgeschlagen. " : "Recherche fehlgeschlagen. ") + msg);
  }
  function showProgress(status, text, opt) {
    const p = $("progress");
    const ext = !!(opt && opt.extend);
    S.progShown = true;
    p.hidden = false;
    p.classList.toggle("extend", ext);
    if (status === "fehler") { renderProgressError(p, text, ext, opt); return; }
    if (!S.prog) progReset();
    const pr = S.prog;
    // Tiefe: Runde und Gesamt-Prozent über alle Runden
    const rm = ROUND_RE.exec(String(text || ""));
    const depthN = Math.max((opt && opt.depth) || 0, rm ? Number(rm[2]) : 0, pr.depth || 1);
    pr.depth = depthN;
    const rest = rm ? String(text).replace(ROUND_RE, "") : String(text || "");
    // Teilrecherche einer Tiefenrunde: "Lieferanten, Kunden und Beteiligungen von X: <Schritt>"
    const labelM = depthN > 1 ? LABEL_RE.exec(rest) : null;
    const body = labelM ? rest.slice(labelM[0].length) : rest;
    let round = 1, rpct = 0;
    let pct;
    if (depthN > 1) {
      round = Math.min(depthN, Math.max(1, (opt && opt.round) || (rm ? Number(rm[1]) : 0) || pr.round || 1));
      if (round !== pr.round) { pr.round = round; pr.rpct = 0; pr.st = -1; pr.facts = {}; }
      const rf = pctOf(body);
      if (rf !== null) pr.rpct = Math.max(pr.rpct, rf);
      rpct = pr.rpct;
      pct = status === "fertig" ? 100 : Math.min(99, ((round - 1) + rpct / 100) / depthN * 100);
    } else pct = status === "fertig" ? 100 : pctOf(text);
    if (pct === null) pct = pr.pct || 2;
    pct = Math.max(pct, pr.pct); pr.pct = pct;
    if (pr.p0 === null) pr.p0 = pct;
    // Station: nur vorwärts, außer eine neue Teilrecherche beginnt (Suche oder neues Firmenlabel)
    if (labelM && !body) { pr.st = 0; pr.facts = {}; }
    const sn = status === "fertig" ? null : stationOf(body);
    if (sn !== null) { if (sn === 0 && pr.st > 0) pr.facts = {}; if (sn === 0 || sn > pr.st) pr.st = sn; }
    const mode = "run" + (ext ? "x" : "") + (depthN > 1 ? "d" : "");
    if (p.dataset.mode !== mode || !p._r) {
      clear(p);
      const r = {};
      r.fill = el("div", { class: "pbar-fill" });
      r.bar = el("div", { class: "pbar", role: "progressbar", "aria-label": ext ? "Fortschritt der Erweiterung" : "Fortschritt der Recherche",
        "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": "0" }, r.fill);
      r.pct = el("span", { class: "ppct", text: "0 %" });
      r.eta = el("span", { class: "peta" });
      r.steps = STATIONS.map((s, i) => el("li", { class: "station" },
        el("span", { class: "st-dot", "aria-hidden": "true" }, el("span", { class: "st-n", text: String(i + 1) })),
        el("b", { class: "st-name", text: s.name }), el("span", { class: "st-desc", text: s.desc })));
      r.now = el("div", { class: "prog-now", "aria-live": "off" }, el("span", { class: "now-dot", "aria-hidden": "true" }), r.nowText = el("span", { class: "now-text", text: "…" }));
      r.facts = el("div", { class: "prog-facts" });
      r.roundB = el("b", { class: "round-badge", text: "Runde 1 von " + depthN });
      r.roundCur = el("p", { class: "round-cur" });
      const deep = depthN > 1;
      p.append(el("div", { class: "progress-card stations" },
        el("h3", { text: ext ? "Karte wird erweitert" : deep ? "Gründliche Recherche läuft" : "Recherche läuft" }),
        el("div", { class: "muted small-text", text: ext ? "Die Karte bleibt sichtbar. Neue Knoten werden danach markiert."
          : deep ? "Das dauert meist drei bis vier Minuten. Jede Runde erweitert das Netz." : "Das dauert meist ein bis zwei Minuten." }),
        deep ? el("div", { class: "round-line" }, r.roundB, el("span", { text: "Gesamtfortschritt über alle Runden" })) : null,
        deep ? r.roundCur : null,
        el("ol", { class: "steps stations-list", "aria-label": "Stationen der Pipeline" }, r.steps),
        r.bar, el("div", { class: "pmeta" }, r.pct, r.eta),
        r.now, r.facts));
      p.dataset.mode = mode; p._r = r;
      pr.stage = -1;
    }
    const r = p._r, stage = status === "fertig" ? STATIONS.length : Math.max(0, pr.st);
    if (depthN > 1) {
      r.roundB.textContent = "Runde " + round + " von " + depthN;
      if (labelM) r.roundCur.textContent = "Aktuelle Frage: " + labelM[0].replace(/: $/, "");
    }
    r.fill.style.width = pct + "%";
    r.bar.setAttribute("aria-valuenow", String(Math.round(pct)));
    r.pct.textContent = Math.round(pct) + " %";
    r.eta.textContent = etaText(pr, pct);
    r.steps.forEach((li, i) => {
      li.className = "station" + (i < stage ? " done" : i === stage ? " active" : "");
      if (i === stage) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    });
    r.nowText.textContent = plainStep(body || rest, pr.facts);
    clear(r.facts);
    for (const [k, v] of factChips(pr.facts)) r.facts.append(el("span", { class: "fact" }, el("small", { text: k }), el("b", { text: v })));
    r.facts.hidden = !r.facts.childNodes.length;
    if (stage !== pr.stage) { pr.stage = stage; announce((ext ? "Erweiterung: " : "Recherche: ") + (STATIONS[stage] ? STATIONS[stage].name : "fertig") + ", " + Math.round(pct) + " Prozent"); }
  }
  const canRetry = (ext, id) => !!S.lastReq && (ext ? S.lastReq.kind === "extend" && S.lastReq.id === id && S.id === id : S.lastReq.kind === "new");
  async function retryLast() {
    const r = S.lastReq;
    if (!r) return;
    try {
      if (r.kind === "extend") {
        await post("/api/investigations/" + r.id + "/extend", r.body);
        beginExtend(r.id);
      } else {
        const x = await post("/api/investigations", r.body);
        progReset(); showProgress("laeuft", "Gestartet"); pollStatus(x.id); loadList();
      }
    } catch (e) { showProgress("fehler", e, { extend: r.kind === "extend", retry: true }); }
  }
  // Fortschritt nur anzeigen, wenn der Nutzer ihn gerade ansieht (nicht über einer anderen geöffneten Karte)
  const watching = (id, ext) => S.progShown && (!ext || S.id === id);
  function pollStatus(id, fromList) {
    clearInterval(S.poll);
    S.runId = id;
    $("start-btn").disabled = true;
    const deadline = Date.now() + 10 * 60 * 1000;  // nach 10 Minuten aufgeben
    const tick = async () => {
      if (S.runId !== id) return;
      if (Date.now() > deadline) {
        clearInterval(S.poll);
        const msg = "Zeitüberschreitung im Browser (10 Minuten). Prüfe die Liste, ob die Untersuchung noch läuft.";
        if (watching(id)) showProgress("fehler", msg); else toast(msg);
        $("start-btn").disabled = false; loadList();
        return;
      }
      try {
        const s = await api("/api/investigations/" + id + "/status");
        if (S.runId !== id) return;
        if (s.status === "fertig") {
          clearInterval(S.poll); $("start-btn").disabled = false;
          const shown = watching(id);
          await loadList();
          if (shown && S.progShown) openInvestigation(id);
          else toast("Recherche fertig, öffnen?", "ok", { label: "Öffnen", fn: () => openInvestigation(id) });
        } else if (s.status === "fehler") {
          clearInterval(S.poll);
          if (watching(id)) showProgress("fehler", s.error || "unbekannt", { retry: canRetry(false, id) });
          else toast("Recherche fehlgeschlagen: " + friendlyError(s.error || "unbekannt"));
          $("start-btn").disabled = false; loadList();
        } else if (watching(id)) showProgress("laeuft", s.step || "", { depth: s.depth, round: s.round });
      } catch (e) { if (watching(id)) showProgress("laeuft", "Status nicht abrufbar (" + friendlyError(e) + ")"); }
    };
    S.poll = setInterval(tick, 1500);
    tick();
  }

  // ---- Karte erweitern ----
  function capturePositions() {
    const pos = {};
    if (S.cy) S.cy.nodes("[type]").forEach((n) => { pos[n.id().slice(1)] = { x: n.position().x, y: n.position().y }; });
    return pos;
  }
  function snapshotExt(id) {
    return { id, ents: new Set(S.data.entities.map((e) => e.id)), rels: new Set(S.data.relations.map((r) => r.id)), pos: capturePositions(),
      vp: S.cy ? { zoom: S.cy.zoom(), pan: Object.assign({}, S.cy.pan()) } : null };
  }
  function beginExtend(id) {
    S.extending = snapshotExt(id);
    S.extRun = { id };
    progReset();
    showProgress("laeuft", "Gestartet", { extend: true });
    pollExtend(id);
    loadList();
  }
  function pollExtend(id) {
    clearInterval(S.poll);
    S.runId = id;
    $("start-btn").disabled = true;
    const deadline = Date.now() + 10 * 60 * 1000;
    const tick = async () => {
      if (S.runId !== id) return;
      if (Date.now() > deadline) {
        clearInterval(S.poll); S.extending = null; S.extRun = null; $("start-btn").disabled = false;
        const msg = "Zeitüberschreitung im Browser (10 Minuten). Prüfe die Liste, ob die Erweiterung noch läuft.";
        if (watching(id, true)) showProgress("fehler", msg, { extend: true }); else toast(msg);
        return;
      }
      try {
        const s = await api("/api/investigations/" + id + "/status");
        if (S.runId !== id) return;
        if (s.status === "laeuft") { if (watching(id, true)) showProgress("laeuft", s.step || "", { extend: true }); }
        else { clearInterval(S.poll); $("start-btn").disabled = false; finishExtend(id, s); }
      } catch (e) { if (watching(id, true)) showProgress("laeuft", "Status nicht abrufbar (" + friendlyError(e) + ")", { extend: true }); }
    };
    S.poll = setInterval(tick, 1500);
    tick();
  }
  async function finishExtend(id, s) {
    const ext = S.extending; S.extending = null; S.extRun = null;
    S.surpCache.delete(id);
    loadList();
    const failed = s.last_extend_error || s.status === "fehler";
    if (S.id !== id) {  // andere Untersuchung offen: nicht ungefragt wegspringen
      if (failed) toast("Erweiterung fehlgeschlagen: " + friendlyError(s.last_extend_error || s.error || "unbekannt"));
      else toast("Recherche fertig, öffnen?", "ok", { label: "Öffnen", fn: () => openInvestigation(id) });
      return;
    }
    if (failed) {
      if (S.progShown) showProgress("fehler", s.last_extend_error || s.error || "unbekannt", { extend: true, retry: canRetry(true, id) });
      else toast("Erweiterung fehlgeschlagen: " + friendlyError(s.last_extend_error || s.error || "unbekannt"));
      return;
    }
    if (!ext) { openInvestigation(id); return; }
    try {
      const data = await api("/api/investigations/" + id);
      if (S.id !== id) return;
      S.data = data;
      $("progress").hidden = true; S.progShown = false;
      prepareGraph(); loadSuggestions(id);
      renderHead(); renderFilters(); renderMap({ prev: ext }); renderHistory(); renderScope(); resetBeleg();
      const nE = data.entities.filter((e) => !ext.ents.has(e.id)).length, nR = data.relations.filter((r) => !ext.rels.has(r.id)).length;
      toast("+" + nE + " Knoten, +" + nR + " Kanten hinzugefügt", "ok");
    } catch (e) { toast("Laden fehlgeschlagen: " + friendlyError(e), null, { label: "Erneut versuchen", fn: () => openInvestigation(id) }); }
  }

  // ---- Untersuchung laden und Karte ----
  function placeholder(icon, title, text) {
    return el("div", { class: "placeholder" }, svgIcon(icon, 40), el("strong", { text: title }), el("span", { class: "small-text", text }));
  }
  // ---- Graphanalyse: Komponenten, Kernnetz, Bündel ----
  const isNum = (x) => typeof x === "number" && !isNaN(x);
  const opOf = (rel) => (isNum(rel) ? Math.max(0.35, Math.min(1, 0.35 + 0.65 * rel)) : 1);
  // fraglich: unbelegt oder von der KI-Prüfung als "trägt nicht" eingestuft (außer von Hand bestätigt)
  const questionable = (r) => r.user_decision !== "bestaetigt" && (r.status === "unbelegt" || r.verify_verdict === "traegt_nicht");
  // Ansicht „Nur Firmen“: Produkte, Technologien und sonstige Personen kommen nicht in die Karte (vor Kernnetz, Komponenten und Bündeln)
  const NON_FIRM = new Set(["produkt", "technologie", "person_sonstiges"]);
  const firmHiddenType = (t) => S.firmsOnly && NON_FIRM.has(t);
  let typeMapFor = null, typeMap = null;
  const firmHiddenId = (id) => {
    if (!S.firmsOnly || !S.data) return false;
    if (typeMapFor !== S.data.entities) { typeMapFor = S.data.entities; typeMap = new Map(typeMapFor.map((e) => [e.id, e.type])); }
    return NON_FIRM.has(typeMap.get(Number(id)));
  };
  const firmEdge = (r) => S.firmsOnly && (firmHiddenId(r.subject_id) || firmHiddenId(r.object_id));
  const viewHidden = (r) => !S.peek.has(r.id) && ((S.view === "reliable" && questionable(r)) || firmEdge(r));
  const viewRels = () => (S.data ? S.data.relations.filter((r) => !(S.view === "reliable" && questionable(r)) && !firmEdge(r)) : []);
  // Kanten ohne inhaltliche Prüfung (Gate 2), die geprüft werden können (wie pending_edges im Server)
  const unchecked = (r) => r.status !== "unbelegt" && !r.verify_verdict && r.user_decision !== "verworfen";
  function prepareGraph() {
    const { entities } = S.data;
    const relations = viewRels();
    const deg = new Map(), nb = new Map(), relsOf = new Map();
    const link = (a, b) => { if (!nb.has(a)) nb.set(a, new Set()); nb.get(a).add(b); };
    const addRel = (id, r) => { if (!relsOf.has(id)) relsOf.set(id, []); relsOf.get(id).push(r); };
    for (const r of relations) {
      addRel(r.subject_id, r); addRel(r.object_id, r);
      deg.set(r.subject_id, (deg.get(r.subject_id) || 0) + 1); deg.set(r.object_id, (deg.get(r.object_id) || 0) + 1);
      link(r.subject_id, r.object_id); link(r.object_id, r.subject_id);
    }
    S.deg = deg; S.relsOf = relsOf;
    S.entRel = new Map(entities.map((e) => [e.id, isNum(e.relevance) ? e.relevance : null]));
    // in der Frage genannt: Feld des Servers, sonst Namensabgleich
    const hasFlag = entities.some((e) => typeof e.in_question === "boolean");
    const q = String(S.data.investigation.question || "").toLowerCase();
    const inQ = (e) => {
      if (hasFlag) return e.in_question === true;
      return [e.name, ...(e.aliases || [])].some((n) => {
        n = String(n || "").toLowerCase().trim();
        if (n.length < 4) return false;
        const i = q.indexOf(n);
        return i >= 0 && !/[a-zäöüß0-9]/.test(q[i - 1] || " ") && !/[a-zäöüß0-9]/.test(q[i + n.length] || " ");
      });
    };
    S.inq = new Set(entities.filter(inQ).map((e) => e.id));
    // Zusammenhangskomponenten
    const parent = new Map(entities.map((e) => [e.id, e.id]));
    const find = (x) => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
    for (const r of relations) if (parent.has(r.subject_id) && parent.has(r.object_id)) parent.set(find(r.subject_id), find(r.object_id));
    const groups = new Map();
    for (const e of entities) { const k = find(e.id); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(e.id); }
    const list = [...groups.values()].map((ids) => ({ ids, size: ids.length, core: false, shown: false, top: [] })).sort((x, y) => y.size - x.size);
    const prevShown = S.revealed;
    S.compOf = new Map();
    list.forEach((c, i) => {
      c.idx = i;
      c.core = c.size < 2 || i === 0 || c.ids.some((id) => S.inq.has(id));  // Einzelknoten regelt „Knoten ohne Kante“
      c.shown = c.ids.some((id) => prevShown.has(id));
      c.top = c.ids.slice().sort((x, y) => (deg.get(y) || 0) - (deg.get(x) || 0)).slice(0, 3).map((id) => entityById(id).name);
      for (const id of c.ids) S.compOf.set(id, c);
    });
    S.comps = list;
    // Blätter bündeln: Grad 1, gleiche Firma und gleicher Typ, ab 6 Stück, nie bei Frage oder hoher Relevanz
    const leaves = new Map();
    for (const e of entities) {
      if ((deg.get(e.id) || 0) !== 1 || S.inq.has(e.id) || (isNum(S.entRel.get(e.id)) && S.entRel.get(e.id) >= 0.6)) continue;
      const hub = [...(nb.get(e.id) || [])][0];
      if (hub === undefined || hub === e.id || (deg.get(hub) || 0) <= 1) continue;
      const key = hub + ":" + e.type;
      if (!leaves.has(key)) leaves.set(key, { key, hub, type: e.type, ids: [], open: S.openB.has(key) });
      leaves.get(key).ids.push(e.id);
    }
    S.bundles = new Map(); S.bundleOf = new Map();
    for (const [k, b] of leaves) {
      if (b.ids.length < 6) continue;
      S.bundles.set(k, b);
      for (const id of b.ids) S.bundleOf.set(id, b);
    }
    for (const k of [...S.openB]) if (!S.bundles.has(k)) S.openB.delete(k);
  }
  // Nach einer Entscheidung: nur Nachschlagetabellen neu rechnen, Komponenten und Bündel der Karte bleiben stehen
  function prepareDerived() {
    const relsOf = new Map();
    for (const r of viewRels()) for (const id of [r.subject_id, r.object_id]) { if (!relsOf.has(id)) relsOf.set(id, []); relsOf.get(id).push(r); }
    S.relsOf = relsOf;
  }
  const compVisible = (id) => { const c = S.compOf.get(id); return !S.core || !c || c.core || c.shown; };
  const bundleLabel = (b, n) => (b.open ? "einklappen" : "+" + n + " " + (PLUR_TYPE[b.type] || "Knoten"));
  function updateCoreRow() {
    const row = $("core-row");
    const islands = S.comps.filter((c) => !c.core);
    row.hidden = !S.data || !islands.length;
    if (row.hidden) return;
    clear(row);
    const nVis = S.comps.filter((c) => c.size >= 2 && (!S.core || c.core || c.shown)).reduce((a, c) => a + c.size, 0);
    const nHid = islands.filter((c) => !c.shown).length;
    row.append(el("span", { class: "core-dot", "aria-hidden": "true" }),
      el("span", { class: "core-text", id: "core-text", text: S.core
        ? "Kernnetz · " + nVis + " Firmen · " + (nHid ? plural(nHid, "Insel", "Inseln") + " ausgeblendet" : "alle Inseln eingeblendet")
        : "Gesamtes Netz · " + nVis + " Firmen · " + plural(islands.length, "Insel", "Inseln") }),
      el("button", { type: "button", id: "core-toggle", class: "btn small", text: S.core ? "Alle zeigen" : "Nur Kernnetz",
        title: S.core ? "Blendet auch die kleinen, getrennten Netze ein" : "Zeigt nur das Hauptnetz und die Netze mit Firmen aus der Frage",
        onclick: () => setCore(!S.core) }));
  }
  function setCore(v) {
    S.core = v;
    renderFilters(); applyFilters(true); updateCoreRow(); refreshOverview();
  }
  function refreshOverview() { if (S.beleg === "overview") resetBeleg(); }
  // Macht Entitäten sichtbar, die in Inseln oder Bündeln stecken. Gibt true zurück, wenn sich etwas geändert hat.
  function reveal(ids, noApply) {
    let changed = false;
    for (const id of ids) {
      const c = S.compOf.get(id);
      if (S.core && c && !c.core && !c.shown) { c.shown = true; S.revealed.add(c.ids[0]); changed = true; }
      const b = S.bundleOf.get(id);
      if (b && !b.open) { setBundle(b, true, true); changed = true; }
    }
    if (changed && !noApply) { applyFilters(); updateCoreRow(); refreshOverview(); }
    return changed;
  }
  function setBundle(b, open, noApply) {
    b.open = open;
    if (open) S.openB.add(b.key); else S.openB.delete(b.key);
    if (!S.cy) return;
    const bn = S.cy.getElementById("b" + b.key);
    if (open && bn.nonempty()) {
      const hub = S.cy.getElementById("e" + b.hub).position(), bp = bn.position();
      const base = Math.atan2(bp.y - hub.y, bp.x - hub.x) || 0;
      const targets = [];
      let ring = 0, placed = 0;
      while (placed < b.ids.length) {
        const R = 64 + ring * 36, cap = Math.max(3, Math.floor((R * 3.84) / 34));
        const take = Math.min(cap, b.ids.length - placed);
        for (let i = 0; i < take; i++) {
          const ang = base + (take === 1 ? 0 : (i / (take - 1) - 0.5) * 3.84);
          targets.push({ x: bp.x + R * Math.cos(ang), y: bp.y + R * Math.sin(ang) });
        }
        placed += take; ring++;
      }
      b.ids.forEach((id, i) => {
        const n = S.cy.getElementById("e" + id);
        n.position({ x: bp.x, y: bp.y });
        if (reduced()) n.position(targets[i]); else n.animate({ position: targets[i] }, { duration: 380, easing: "ease-out-cubic" });
      });
    }
    if (!noApply) { applyFilters(); updateCoreRow(); }
  }
  function revealIsland(c) {
    c.shown = true; S.revealed.add(c.ids[0]);
    applyFilters(); updateCoreRow(); refreshOverview();
    if (S.cy) zoomToEles(S.cy.nodes("[type]").filter((n) => c.ids.includes(Number(n.id().slice(1))) && !n.hasClass("fhide")), 70, 1.1);
  }
  function zoomToEles(eles, pad, maxZ) {
    if (!S.cy || !eles || eles.empty()) return;
    const bb = eles.boundingBox({ includeLabels: false }), h = S.cy.height();
    // liegt das Lagebild links über der Karte, nur die freie Fläche rechts davon nutzen
    const bx = $("brief"), inset = bx && !bx.hidden && S.brief ? Math.min(bx.offsetLeft + bx.offsetWidth, S.cy.width() * 0.7) : 0;
    const w = S.cy.width() - inset;
    const z = Math.max(S.cy.minZoom(), Math.min(maxZ || 1.3, w / (bb.w + 2 * pad), h / (bb.h + 2 * pad)));
    const opt = inset ? { zoom: z, pan: { x: inset + w / 2 - (bb.x1 + bb.w / 2) * z, y: h / 2 - (bb.y1 + bb.h / 2) * z } } : { zoom: z, center: { eles } };
    S.cy.animate(opt, { duration: reduced() ? 0 : 550, easing: "ease-in-out-cubic" });
  }

  // ---- Texte: Sätze, Plaketten, Zusammenfassung ----
  function nameLink(id, name) {
    return el("button", { type: "button", class: "nm-link", title: "Firma öffnen", onclick: () => focusEntity(id) }, name);
  }
  function verbOf(p) { return PRED_VERB[p] || "steht in Beziehung zu"; }
  function sentenceText(r) { return r.subject_name + " " + verbOf(r.predicate) + " " + r.object_name; }
  function sentenceEl(r) {
    return el("span", { class: "sent" }, nameLink(r.subject_id, r.subject_name), " ", el("span", { class: "verb", text: verbOf(r.predicate) }), " ", nameLink(r.object_id, r.object_name));
  }
  function statusPlain(r) {
    const nSrc = new Set((r.evidences || []).map((e) => e.source_url)).size;
    if (r.status === "belegt") return "Wörtlich belegt in " + plural(nSrc || 1, "Quelle", "Quellen");
    if (r.status === "belegt_unscharf") return "Sinngemäß belegt";
    return "Nicht belegt";
  }
  function computeSummary(id) {
    const out = {};
    const add = (key, other, name, status) => {
      const arr = out[key] || (out[key] = []);
      const ex = arr.find((x) => x.id === other);
      if (ex) { if (status === "belegt") ex.status = status; return; }
      arr.push({ id: other, name, status });
    };
    for (const r of S.data.relations) {
      if (r.user_decision === "verworfen") continue;
      const fwd = r.subject_id === id;
      if (!fwd && r.object_id !== id) continue;
      const o = fwd ? r.object_id : r.subject_id, nm = fwd ? r.object_name : r.subject_name;
      const map = {
        liefert_an: fwd ? "liefert_an" : "bezieht_von", gehoert_zu: fwd ? "gehoert_zu" : "toechter",
        besitzt_beteiligung: fwd ? "beteiligt_an" : "beteiligte", kooperiert_mit: "kooperiert_mit", konkurriert_mit: "konkurrenten",
        nutzt_technologie: fwd ? "nutzt" : "genutzt_von", produziert: fwd ? "produziert" : "hergestellt_von", sonstiges: "sonstiges",
      };
      add(map[r.predicate] || "sonstiges", o, nm, r.status);
    }
    return out;
  }
  function summaryOf(e) {
    const s = e.summary && typeof e.summary === "object" ? e.summary : null;
    // Server-Zusammenfassung nutzen, außer an der Firma hängt eine vom Nutzer verworfene Kante (dann sicher selbst rechnen)
    const rej = S.data.relations.some((r) => r.user_decision === "verworfen" && (r.subject_id === e.id || r.object_id === e.id));
    if (s && !rej) return s;
    return computeSummary(e.id);
  }

  function resetBeleg() {
    S.beleg = "overview";
    const box = $("beleg"); clear(box);
    const actors = S.data ? centralActors() : [];
    const islands = S.data ? S.comps.filter((c) => !c.core) : [];
    if (!actors.length && !islands.length) {
      box.append(placeholder(["M10 36 24 12l14 24", "M16 28h16"], "Nichts ausgewählt", "Klicke auf eine Kante oder einen Knoten der Karte, um die Belege zu sehen."));
      return;
    }
    box.append(el("div", { id: "surprise", class: "surprise" }));
    fillSurprise(); ensureSurprises();
    box.append(el("div", { class: "sec-title sec-first", text: "Zentrale Akteure" }),
      el("p", { class: "muted small-text", style: "margin-bottom:8px", text: "Firmen, über die die meisten Wege zwischen anderen Firmen laufen. Klicke auf eine Kante oder einen Knoten für Belege." }));
    for (const a of actors) {
      const ts = TYPE_STYLE[a.type] || { color: "#6b7280", shape: "ellipse" };
      box.append(el("button", { type: "button", class: "actor", onclick: () => focusEntity(a.id) },
        el("i", { class: "dot", style: "background:" + ts.color + ";border-radius:" + (ts.shape === "ellipse" ? "50%" : "2px") }),
        el("span", { class: "nm", text: a.name }), el("span", { class: "ct", text: plural(a.deg, "Verbindung", "Verbindungen") })));
    }
    if (islands.length) {
      const d = el("details", { class: "islands", id: "islands" }, el("summary", {}, "Weitere Inseln ", el("span", { class: "count-pill", text: String(islands.length) })));
      d.append(el("p", { class: "muted small-text", style: "margin:4px 0 6px", text: "Kleine Netze, die mit dem Hauptnetz nicht verbunden sind. Ein Klick blendet die Insel ein und zoomt hin." }));
      for (const c of islands.slice().sort((x, y) => y.size - x.size)) {
        d.append(el("button", { type: "button", class: "island-row" + (S.core && !c.shown ? "" : " on"), onclick: () => revealIsland(c),
          title: c.shown || !S.core ? "Zur Insel zoomen" : "Insel einblenden" },
          el("span", { class: "isl-names", text: c.top.join(", ") }), el("span", { class: "ct", text: plural(c.size, "Firma", "Firmen") })));
      }
      if (S.openIslands) d.open = true;
      d.addEventListener("toggle", () => { S.openIslands = d.open; });
      box.append(d);
    }
    box.append(el("div", { class: "tipp" }, "Tipp: Zwei Firmen verbinden mit ",
      el("a", { href: "#", class: "scope-link", text: "Verbindung finden", onclick: (ev) => { ev.preventDefault(); openConnect(null); } }), "."));
  }
  function centralActors() {
    if (!S.cy) return [];
    const nodes = S.cy.nodes("[type]").not(".fhide");
    const edges = S.cy.edges('[status != "unbelegt"]').not(".bedge").not(".fhide").not(".rejected");
    if (edges.empty()) return [];
    const els = nodes.union(edges);
    const bc = els.betweennessCentrality({ directed: false });
    return nodes.map((n) => ({ n, b: bc.betweenness(n) })).filter((x) => x.b > 0).sort((x, y) => y.b - x.b).slice(0, 6)
      .map((x) => ({ id: Number(x.n.id().slice(1)), name: x.n.data("name"), type: x.n.data("type"), deg: S.deg.get(Number(x.n.id().slice(1))) || 0 }));
  }
  function backBtn() {
    return el("button", { type: "button", class: "btn ghost small back-link", text: "← Übersicht", onclick: () => { clearFocus(false); clearPeek(); if (S.cy) S.cy.elements().unselect(); resetBeleg(); } });
  }
  async function openInvestigation(id) {
    try {
      const data = await api("/api/investigations/" + id);
      closeBrief(true); S.id = id; S.data = data; S.latest = []; S.extending = null; $("connect-bar").hidden = true;
      S.hidden = { type: new Set(), pred: new Set(), status: new Set() }; S.hideRej = false; S.hideIso = true; S.time = "all";
      S.core = true; S.revealed = new Set(); S.openB = new Set(); S.openIslands = false; S.sugg = null; S.suggFor = null;
      S.view = "reliable"; S.peek = new Set(); S.peekN = new Set(); S.countUp = true; stopStory(true);
      $("progress").hidden = true; S.progShown = false;
      if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
      prepareGraph();
      renderHead(); renderFilters(); renderMap(); renderHistory(); renderScope();
      clear($("answers")); clear($("followups")); $("ask-status").textContent = ""; syncModeCompact();
      resetBeleg();
      loadSuggestions(id);
      for (const li of $("inv-list").children) li.classList.remove("active");
      loadList();
      // Läuft gerade eine Erweiterung dieser Untersuchung: Zustand neu aufnehmen, damit finishExtend die Karte neu lädt
      if (S.extRun && S.extRun.id === id) {
        S.extending = snapshotExt(id);
        showProgress("laeuft", "Erweiterung läuft", { extend: true });
      }
    } catch (e) { toast("Laden fehlgeschlagen: " + friendlyError(e), null, { label: "Erneut versuchen", fn: () => openInvestigation(id) }); }
  }

  function relCounts(rels) {
    const c = { belegt: 0, belegt_unscharf: 0, unbelegt: 0 };
    for (const r of rels) if (r.status in c) c[r.status]++;
    return c;
  }
  function tile(label, value, cls, small, title) {
    return el("div", { class: "tile" + (cls ? " " + cls : ""), title },
      el("div", { class: "k", text: label }),
      el("div", { class: "v" }, String(value), small ? el("small", { text: small }) : null));
  }
  function conflictsOf(relId) {
    const out = [];
    for (const c of S.data.conflicts || []) {
      if (c.a === relId) out.push({ other: c.b, grund: c.grund });
      else if (c.b === relId) out.push({ other: c.a, grund: c.grund });
    }
    return out;
  }
  function edgeClasses(r) {
    return [r.user_decision === "verworfen" ? "rejected" : "", r.user_decision === "bestaetigt" ? "confirmed" : "",
      conflictsOf(r.id).length ? "conflict" : "", verdictOf(r) === "traegt_nicht" ? "g2bad" : ""].filter(Boolean).join(" ");
  }
  function edgeLabel(r) {
    return (conflictsOf(r.id).length ? "⚠ " : "") + predLabel(r.predicate) + (r.zeitbezug === "historisch" ? " (früher)" : "")
      + (r.user_decision === "verworfen" ? " (verworfen)" : "");
  }
  const timeOf = (r) => (r.zeitbezug === "aktuell" ? "aktuell" : r.zeitbezug === "historisch" ? "historisch" : "unklar");
  const TIME_OPTS = [["all", "Alle", "Alle Beziehungen"], ["aktuell", "Aktuell", "Beziehung besteht heute"],
    ["historisch", "Früher", "Beziehung beendet"], ["unklar", "Offen", "Zeitbezug in der Quelle unklar"]];
  function relFiltered(r) {
    return S.hidden.pred.has(r.predicate) || S.hidden.status.has(r.status) || (S.hideRej && r.user_decision === "verworfen")
      || (S.time !== "all" && timeOf(r) !== S.time) || viewHidden(r);
  }
  function renderTimeSeg() {
    const wrap = $("time-wrap"), box = $("time-seg");
    clear(box);
    const rels = S.data ? viewRels() : [];
    wrap.hidden = !rels.length;
    const c = { aktuell: 0, historisch: 0, unklar: 0 };
    for (const r of rels) c[timeOf(r)]++;
    for (const [k, label, tip] of TIME_OPTS) {
      const n = k === "all" ? rels.length : c[k];
      box.append(el("button", { type: "button", class: "seg-btn" + (S.time === k ? " active" : ""), "data-time": k, "aria-pressed": String(S.time === k),
        title: tip + " (" + plural(n, "Kante", "Kanten") + ")", disabled: k !== "all" && !n && S.time !== k, onclick: () => setTime(k) },
      label, " ", el("span", { class: "seg-n", text: String(n) })));
    }
  }
  function renderViewBar() {
    const wrap = $("view-wrap");
    const nQ = S.data ? S.data.relations.filter(questionable).length : 0;
    wrap.hidden = !nQ;
    for (const b of wrap.querySelectorAll(".seg-btn")) { const on = b.dataset.view === S.view; b.classList.toggle("active", on); b.setAttribute("aria-pressed", String(on)); }
    renderFirmBar();
    renderVerifyHint();
    const note = $("view-note"); clear(note);
    if (!nQ) return;
    note.append(el("b", { text: String(nQ) }), " " + (nQ === 1 ? "fragliche Kante " : "fragliche Kanten ") + (S.view === "reliable" ? "ausgeblendet" : "eingeblendet"));
    note.title = "Fraglich heißt: unbelegt oder von der KI-Prüfung als „trägt nicht“ eingestuft";
  }
  function renderFirmBar() {
    const b = $("firm-btn");
    if (!b) return;
    const n = S.data ? S.data.entities.filter((e) => NON_FIRM.has(e.type)).length : 0;
    b.hidden = !n;
    b.classList.toggle("active", S.firmsOnly); b.setAttribute("aria-pressed", String(S.firmsOnly));
    b.title = "Blendet Produkte, Technologien und sonstige Personen (" + n + ") samt ihrer Kanten aus, übrig bleibt das Firmennetz";
  }
  function setFirms(on) {
    if (!S.data || S.firmsOnly === on) return;
    S.firmsOnly = on;
    try { localStorage.setItem("rk_firms", on ? "1" : "0"); } catch (_) { /* Speicher nicht verfügbar */ }
    S.peek = new Set(); S.peekN = new Set(); S.revealed = new Set(); S.openB = new Set(); S.openIslands = false;
    S.surpCache.delete(S.id);
    prepareGraph();
    renderHead(); renderFilters(); renderMap(); resetBeleg();
    announce(on ? "Nur Firmen eingeschaltet" : "Nur Firmen ausgeschaltet");
  }
  // Hinweis auf Kanten ohne inhaltliche Prüfung mit Knopf zum Nachholen (kostet etwa 0,03 Cent je Kante)
  function renderVerifyHint() {
    const box = $("verify-hint");
    if (!box) return;
    const n = S.data ? S.data.relations.filter(unchecked).length : 0;
    box.hidden = !n && !S.verifying;
    if (box.hidden) { clear(box); return; }
    if (S.verifying) return;
    clear(box);
    const cost = Math.max(1, Math.round(n * 0.03));
    box.append(el("span", { class: "vh-text", text: (n === 1 ? "1 Kante ist" : n + " Kanten sind") + " noch nicht inhaltlich geprüft." }),
      el("button", { type: "button", class: "btn small", id: "verify-btn", text: "Jetzt prüfen (ca. " + cost + " Cent)",
        title: "Die KI-Prüfung (nano) liest die Zitate nach. Das Ergebnis ändert nur die Ansicht Verlässlich, nicht den Status.", onclick: runVerify }));
  }
  async function runVerify() {
    const id = S.id, box = $("verify-hint");
    if (!id || S.verifying) return;
    S.verifying = true;
    clear(box); box.hidden = false;
    box.append(el("span", { class: "vh-text", text: "Prüfe … (dauert bis zu einer Minute)" }), el("button", { type: "button", class: "btn small", id: "verify-btn", text: "Prüfe …", disabled: true }));
    try {
      const res = await post("/api/investigations/" + id + "/verify", {});
      S.verifying = false;
      const d = res.distribution || {};
      if (S.id === id) {
        const data = await api("/api/investigations/" + id);
        if (S.id === id) {
          const snap = snapshotExt(id);
          S.data = data; S.surpCache.delete(id);
          S.peek = new Set(); S.peekN = new Set();
          prepareGraph();
          renderHead(); renderFilters(); renderMap({ prev: snap }); renderHistory(); renderScope(); resetBeleg();
        }
      }
      toast("Geprüft: " + (d.traegt || 0) + " tragen, " + (d.teilweise || 0) + " teilweise, " + (d.traegt_nicht || 0) + " tragen nicht"
        + (res.failed ? " (" + res.failed + " ohne Urteil)" : ""), "ok");
    } catch (e) {
      S.verifying = false;
      if (S.data && S.id === id) renderVerifyHint();
      toast("Prüfung fehlgeschlagen: " + friendlyError(e));
    }
  }
  function clearPeek() {
    if (!S.peek.size && !S.peekN.size) return;
    S.peek = new Set(); S.peekN = new Set();
    if (S.cy) applyFilters();
  }
  function setView(v) {
    if (!S.data || S.view === v) return;
    S.view = v; S.peek = new Set(); S.peekN = new Set(); S.revealed = new Set(); S.openB = new Set(); S.openIslands = false;
    S.surpCache.delete(S.id);
    prepareGraph();
    renderHead(); renderFilters(); renderMap(); resetBeleg();
    announce(v === "reliable" ? "Ansicht Verlässlich" : "Alle Kanten");
  }
  function setTime(k) {
    S.time = k;
    renderTimeSeg();
    for (const i of document.querySelectorAll("input[name=ftime]")) i.checked = i.value === k;
    applyFilters(true);
    refreshOverview();
  }
  function resetFilters() {
    S.hidden = { type: new Set(), pred: new Set(), status: new Set() }; S.hideRej = false; S.time = "all";
    renderFilters(); renderTimeSeg(); applyFilters(true); refreshOverview();
  }
  function refreshEdgeState() {
    if (!S.cy) return;
    S.cy.batch(() => {
      for (const r of S.data.relations) {
        const e = S.cy.getElementById("k" + r.id);
        if (e.empty()) continue;
        e.removeClass("rejected confirmed conflict g2bad").addClass(edgeClasses(r));
        e.data("label", edgeLabel(r)); e.data("w", edgeW(r)); e.data("wh", edgeW(r) + 1.2);
      }
    });
    applyFilters();
  }

  // ---- Filter ----
  function checkbox(group, key, label) {
    const cb = el("input", { type: "checkbox" });
    cb.checked = !S.hidden[group].has(key);
    cb.addEventListener("change", () => {
      if (cb.checked) S.hidden[group].delete(key); else S.hidden[group].add(key);
      applyFilters();
    });
    return el("label", {}, cb, label);
  }
  function renderFilters() {
    const f = $("filters"); clear(f);
    const { entities, relations } = S.data;
    const types = [...new Set(entities.map((e) => e.type))];
    const preds = [...new Set(relations.map((r) => r.predicate))];
    const grp = (title, items, one) => el("div", { class: "grp" }, el("div", { class: "grp-title", text: title }),
      el("div", { class: "grp-items" + (one ? " one" : "") }, items));
    f.append(grp("Knotentyp", types.map((t) => checkbox("type", t, (TYPE_STYLE[t] || { label: t }).label))));
    f.append(grp("Beziehung", preds.map((p) => checkbox("pred", p, predLabel(p)))));
    f.append(grp("Status", ["belegt", "belegt_unscharf", "unbelegt"].map((k) => checkbox("status", k, STATUS[k].label)), true));
    f.append(grp("Zeitbezug", TIME_OPTS.map(([k, label]) => {
      const rd = el("input", { type: "radio", name: "ftime", value: k });
      rd.checked = S.time === k;
      rd.addEventListener("change", () => { if (rd.checked) setTime(k); });
      return el("label", {}, rd, label);
    }), true));
    const rej = el("input", { type: "checkbox" });
    rej.addEventListener("change", () => { S.hideRej = rej.checked; applyFilters(); });
    // Knoten ohne sichtbare Kante standardmäßig aus, sonst stehen viele Einzelknoten aus Randquellen herum
    const iso = el("input", { type: "checkbox" });
    iso.checked = S.hideIso;
    iso.addEventListener("change", () => { S.hideIso = iso.checked; applyFilters(true); });
    const core = el("input", { type: "checkbox", id: "f-core" });
    core.checked = S.core;
    core.addEventListener("change", () => setCore(core.checked));
    const anz = [el("label", {}, rej, "verworfene ausblenden"), el("label", {}, iso, "Knoten ohne Kante ausblenden")];
    if (S.comps.some((c) => !c.core)) anz.unshift(el("label", { title: "Blendet kleine, getrennte Netze aus" }, core, "Nur Kernnetz"));
    f.append(grp("Anzeige", anz, true));
    updateFilterCount();
  }
  function updateFilterCount() {
    const n = S.hidden.type.size + S.hidden.pred.size + S.hidden.status.size + (S.hideRej ? 1 : 0) + (S.time !== "all" ? 1 : 0);
    const l = $("filter-label"); l.textContent = "Filter";
    if (n) l.append(" ", el("span", { class: "count", text: String(n) }));
  }
  function applyFilters(fit) {
    if (!S.cy) return;
    const cy = S.cy;
    cy.batch(() => {
      cy.nodes("[type]").forEach((n) => {
        const id = Number(n.id().slice(1)), b = S.bundleOf.get(id);
        n.toggleClass("fhide", S.hidden.type.has(n.data("type")) || (firmHiddenType(n.data("type")) && !S.peekN.has(id)) || !compVisible(id) || !!(b && !b.open));
      });
      for (const r of S.data.relations) {
        const e = cy.getElementById("k" + r.id);
        if (e.empty()) continue;
        e.toggleClass("fhide", relFiltered(r) || e.source().hasClass("fhide") || e.target().hasClass("fhide"));
      }
      // Bündelknoten: sichtbar, solange die Firma sichtbar ist und mindestens ein Blatt eine sichtbare Kante hat
      for (const b of S.bundles.values()) {
        const bn = cy.getElementById("b" + b.key), be = cy.getElementById("bk" + b.key);
        if (bn.empty()) continue;
        const nVis = b.ids.filter((id) => {
          const n = cy.getElementById("e" + id);
          return n.nonempty() && !S.hidden.type.has(n.data("type")) && (S.relsOf.get(id) || []).some((r) => !relFiltered(r));
        }).length;
        const hide = cy.getElementById("e" + b.hub).hasClass("fhide") || nVis === 0;
        bn.toggleClass("fhide", hide).toggleClass("open", b.open).data("name", bundleLabel(b, nVis));
        be.toggleClass("fhide", hide);
      }
      // Knoten ohne sichtbare Kante: bei „Knoten ohne Kante ausblenden“ immer, in der verlässlichen Ansicht auch Knoten, die nur an fraglichen Kanten hängen
      if (S.hideIso || S.view === "reliable") {
        cy.nodes("[type]").forEach((n) => {
          if (n.hasClass("fhide") || S.peekN.has(Number(n.id().slice(1)))) return;
          if (!n.connectedEdges().filter((e) => !e.hasClass("fhide")).empty()) return;
          if (S.hideIso || n.connectedEdges("[status]").nonempty()) n.addClass("fhide");
        });
      }
    });
    updateFilterCount();
    updateEmptyHint();
    if (fit) fitView();
  }
  // Hinweis in der Kartenmitte, wenn keine Kante sichtbar ist
  function showEmptyHint(kind) {
    const box = $("empty");
    if (box.dataset.kind === kind && !box.hidden) return;
    clear(box);
    box.classList.remove("start", "hero"); box.classList.add("hint"); box.dataset.kind = kind;
    const icon = svgIcon(["M14 33 24 15l10 18", "M9 33a5 5 0 1 0 10 0a5 5 0 1 0-10 0", "M19 15a5 5 0 1 0 10 0a5 5 0 1 0-10 0", "M29 33a5 5 0 1 0 10 0a5 5 0 1 0-10 0"], 40);
    if (kind === "weak") {
      box.append(icon, el("strong", { text: "Keine verlässliche Kante vorhanden." }),
        el("p", { class: "lead", text: "Alle Kanten dieser Untersuchung sind unbelegt oder tragen laut KI-Prüfung inhaltlich nicht." }),
        el("button", { type: "button", class: "btn primary", text: "Alle Kanten zeigen", onclick: () => setView("all") }));
    } else if (kind === "none") {
      box.append(icon, el("strong", { text: "Keine belegten Beziehungen gefunden." }),
        el("p", { class: "lead", text: "Versuche eine Frage nach Beziehungen oder eigene URLs." }),
        el("button", { type: "button", class: "btn primary", text: "Neue Recherche", onclick: () => openModal() }));
    } else {
      box.append(icon, el("strong", { text: "Keine Beziehung passt zu den gewählten Filtern." }),
        el("button", { type: "button", class: "btn", text: "Filter zurücksetzen", onclick: resetFilters }));
    }
    box.hidden = false;
  }
  function updateEmptyHint() {
    const box = $("empty");
    if (!S.data || !S.cy) return;
    const vis = S.cy.edges("[status]").not(".fhide").length;
    if (vis > 0) { if (box.dataset.kind) { box.hidden = true; box.dataset.kind = ""; } return; }
    showEmptyHint(!S.data.relations.length ? "none" : S.view === "reliable" && !viewRels().length ? "weak" : "filter");
  }
  function fitView() {
    if (!S.cy) return;
    S.cy.resize();
    const vis = S.cy.elements().not(".fhide");
    if (vis.nonempty()) S.cy.fit(vis, 36);
  }

  function renderHead() {
    const { investigation: inv, relations, sources } = S.data;
    const st = inv.stats || {};
    const c = relCounts(relations);
    $("head-q").textContent = inv.question;
    $("head-q").title = inv.question;
    document.title = "Recherchekarte · " + cut(inv.question, 60);
    $("head-sub").textContent = [fmtDate(inv.created_at, false), "Untersuchung " + inv.id].join(" · ") + (inv.prompt_version ? " · Prompt " + inv.prompt_version : "");
    $("brief-btn").hidden = false; $("filter-wrap").hidden = false; $("export-wrap").hidden = false; $("connect-btn").hidden = false;
    const xe = $("extend-err");
    xe.hidden = !inv.last_extend_error;
    clear(xe);
    if (inv.last_extend_error) {
      xe.append(el("span", { text: "Letzte Erweiterung fehlgeschlagen: " + friendlyError(inv.last_extend_error) + " " }),
        el("button", { type: "button", class: "btn small", text: "Neue Erweiterung", onclick: () => openModal(undefined, { extend: true }) }));
    }
    renderTimeSeg();
    renderViewBar();
    renderSteps();
    $("search-box").hidden = false; $("legend-box").hidden = false; $("zoom-box").hidden = false;
    const m = $("metrics"); clear(m); m.hidden = false;
    const okSrc = st.n_sources_ok !== undefined ? st.n_sources_ok : sources.filter((s) => s.ok).length;
    const total = relations.length;
    const pct = (n) => (total ? Math.round((n / total) * 100) + " %" : "");
    const nConf = (S.data.conflicts || []).length;
    const share = linkedShare();
    const nView = viewRels().length;
    const gate = st.gate_quote === null || st.gate_quote === undefined ? "" : "Gate-Quote " + Math.round(st.gate_quote * 100) + " %";
    const checked = relations.filter((r) => verdictOf(r)), nTr = checked.filter((r) => r.verify_verdict === "traegt").length;
    const nBelTr = relations.filter((r) => r.status === "belegt" && r.verify_verdict === "traegt").length;
    m.append(
      tile("Kanten", nView, "", nView < total ? "von " + total : "", nView < total ? [S.view === "reliable" ? "Verlässliche Ansicht: fragliche Kanten sind ausgeblendet" : "", S.firmsOnly ? "Nur Firmen: Kanten zu Produkten und Technologien sind ausgeblendet" : ""].filter(Boolean).join("\n") : undefined),
      tile("Belegt", c.belegt, "ok", pct(c.belegt), (gate || "Zitat wörtlich in der Quelle") + (checked.length ? "\ndavon inhaltlich tragend: " + nBelTr : "")),
      // Anteil tragender Kanten unter den geprüften (aussagekräftiger als der Prüfanteil, 06.10.)
      ...(checked.length ? [tile("Inhalt trägt", nTr, "ok", Math.round((nTr / checked.length) * 100) + " %", "KI-Prüfung (nano): " + checked.length + " von " + total
        + " Kanten geprüft, davon " + nTr + " mit „trägt“. Bitte selbst kontrollieren.")] : []),
      tile("Unscharf", c.belegt_unscharf, "", pct(c.belegt_unscharf)),
      tile("Quellen", okSrc + "/" + sources.length, "", "", "Quellen erfolgreich geladen"),
      tile("Vernetzung", share === null ? "-" : Math.round(share * 100) + " %", "", "",
        "Anteil der Firmen im größten zusammenhängenden Netz der aktuellen Ansicht"),
      tile("Kosten", cents(inv.cost_usd), "", "", "Laufzeit " + (inv.runtime_s !== null && inv.runtime_s !== undefined ? Math.round(inv.runtime_s) + " s" : "-")
        + (inv.prompt_version ? " · Prompt " + inv.prompt_version : "")),
      ...(nConf ? [tile("Widersprüche", nConf, "warn", "", "Mögliche Widersprüche zwischen Kanten")] : []));
    if (S.countUp) {
      S.countUp = false;
      for (const v of m.querySelectorAll(".tile .v")) {
        const t = v.firstChild, mm = t && /^(\d+)( %)?$/.exec(t.nodeValue);
        if (mm) countTo(t, Number(mm[1]), mm[2] || "", 480);
      }
    }
    buildLegend();
    updateCoreRow();
    renderSources();
  }

  // ---- Legende ----
  const SVGNS = "http://www.w3.org/2000/svg";
  function svgEl(tag, attrs, ...kids) {
    const n = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
    for (const k of kids) n.append(k);
    return n;
  }
  function legendSvg(w, h, ...kids) {
    return svgEl("svg", { viewBox: "0 0 " + w + " " + h, width: w, height: h, "aria-hidden": "true", class: "lg-ico" }, ...kids);
  }
  function shapeIcon(shape, color) {
    const c = 9, r = 6.6;
    const pts = (n, rot) => Array.from({ length: n }, (_, i) => { const a = rot + (i / n) * Math.PI * 2; return (c + r * Math.cos(a)).toFixed(1) + "," + (7 + r * Math.sin(a)).toFixed(1); }).join(" ");
    let f;
    if (shape === "ellipse") f = svgEl("circle", { cx: c, cy: 7, r: r - 0.5, fill: color });
    else if (shape === "diamond") f = svgEl("polygon", { points: pts(4, 0), fill: color });
    else if (shape === "round-rectangle") f = svgEl("rect", { x: c - 6, y: 1.8, width: 12, height: 10.4, rx: 3, fill: color });
    else if (shape === "hexagon") f = svgEl("polygon", { points: pts(6, 0), fill: color });
    else if (shape === "octagon") f = svgEl("polygon", { points: pts(8, Math.PI / 8), fill: color });
    else f = svgEl("polygon", { points: pts(3, -Math.PI / 2), fill: color });
    return legendSvg(18, 14, f);
  }
  function lineIcon(color, dashed, w, arrow) {
    const kids = [svgEl("line", { x1: 1, y1: 7, x2: arrow === false ? 25 : 20, y2: 7, stroke: color, "stroke-width": w || 2, "stroke-linecap": "round", "stroke-dasharray": dashed ? "4 3" : "none" })];
    if (arrow !== false) kids.push(svgEl("polygon", { points: "19,3 26,7 19,11", fill: color }));
    return legendSvg(28, 14, ...kids);
  }
  function buildLegend() {
    const lg = $("legend"); clear(lg);
    const item = (ico, text, title) => el("span", { class: "lg-item", title }, ico, text);
    const row = (label, ...items) => el("div", { class: "lg-row", "data-row": label }, ...items);
    const short = { person_sonstiges: "Sonstige" };
    const more = el("button", { type: "button", id: "legend-more", class: "lg-more", "aria-expanded": "false", "aria-controls": "legend-extra",
      title: "Weitere Zeichen und Erklärungen" }, "Mehr");
    const extra = el("div", { id: "legend-extra", class: "lg-extra", hidden: true },
      row("Linien",
        item(legendSvg(32, 14, svgEl("line", { x1: 1, y1: 3, x2: 31, y2: 3, stroke: P.eBel, "stroke-width": 1.4 }), svgEl("line", { x1: 1, y1: 10, x2: 31, y2: 10, stroke: P.eBel, "stroke-width": 3 })),
          "Dicke = Quellen", "Dicke = Anzahl unabhängiger Quellen-Domains (1 dünn, 2 mittel, 3 und mehr dick)"),
        item(legendSvg(24, 14, svgEl("line", { x1: 1, y1: 7, x2: 23, y2: 7, stroke: P.eBel, "stroke-width": 2 }), svgEl("circle", { cx: 12, cy: 7, r: 6.5, fill: P.badLine, "fill-opacity": ".25" }),
          svgEl("text", { x: 12, y: 10.6, "text-anchor": "middle", "font-size": 9.5, "font-weight": 700, fill: P.bad }, document.createTextNode("!"))),
        "trägt nicht", "Rötlich markiert: die KI-Prüfung (nano) sagt, das Zitat trägt die Beziehung inhaltlich nicht")),
      row("Zeichen",
        item(legendSvg(32, 16, svgEl("circle", { cx: 6, cy: 8, r: 3.5, fill: P.grey }), svgEl("circle", { cx: 21, cy: 8, r: 7, fill: P.grey })), "Größe = Verbindungen"),
        item(legendSvg(18, 16, svgEl("circle", { cx: 9, cy: 8, r: 5, fill: P.grey, stroke: "#d97706", "stroke-width": 2.6 })), "neu hinzugefügt"),
        item(legendSvg(20, 16, svgEl("circle", { cx: 10, cy: 8, r: 8, fill: ACC, "fill-opacity": ".3" }), svgEl("circle", { cx: 10, cy: 8, r: 4.5, fill: P.grey })), "in der Frage genannt"),
        item(legendSvg(22, 16, svgEl("circle", { cx: 11, cy: 8, r: 6.5, fill: P.greyFill, stroke: P.grey, "stroke-width": 1.4, "stroke-dasharray": "3 2" })), "+N gebündelt", "Mehrere gleichartige Einzelknoten an einer Firma. Klick klappt auf und zu."),
        el("span", { class: "lg-item lg-dir", title: "Der Pfeil zeigt vom Subjekt zum Objekt der Beziehung" }, el("b", { text: "A → B" }), "Richtung"),
        el("span", { class: "lg-item", title: "Beziehung besteht laut Quelle nicht mehr" }, el("span", { class: "lg-pill", text: "früher" }), "= Beziehung beendet")),
      el("div", { class: "lg-note" }, el("b", { text: "belegt" }), " = das Zitat steht wörtlich in der Quelle. Linien: ", el("b", { text: "dicker" }),
        " = mehr unabhängige Quellen-Domains. ", el("span", { class: "lg-warn", text: "⚠ rötlich" }),
        " = die KI-Prüfung (nano) sagt, das Zitat trägt die Beziehung nicht. Bitte selbst im Beleg kontrollieren."));
    lg.append(
      row("Knoten", ...Object.entries(TYPE_STYLE).map(([k, t]) => item(shapeIcon(t.shape, t.color), short[k] || t.label, t.label)), more),
      row("Linien",
        item(lineIcon(STATUS.belegt.edge, false), "belegt", "Zitat steht wörtlich in der Quelle"),
        item(lineIcon(STATUS.belegt_unscharf.edge, false), "unscharf", "Zitat nur sinngemäß in der Quelle gefunden"),
        item(lineIcon(STATUS.unbelegt.edge, true), "unbelegt", "Kein passendes Zitat in der Quelle"),
        item(lineIcon(ACC, true, 3), "Antwort", "Antwort oder Pfad auf der Karte")),
      extra);
    more.addEventListener("click", () => { const o = extra.hidden; extra.hidden = !o; more.setAttribute("aria-expanded", String(o)); });
    let open = true;
    try { const v = localStorage.getItem(LEGEND_KEY); if (v !== null) open = v === "1"; } catch (_) { /* privater Modus */ }
    setLegendOpen(open, true);
  }
  function setLegendOpen(open, noSave) {
    $("legend-box").classList.toggle("collapsed", !open);
    $("legend-toggle").setAttribute("aria-expanded", String(open));
    $("legend-toggle").title = open ? "Legende einklappen" : "Legende ausklappen";
    if (!noSave) { try { localStorage.setItem(LEGEND_KEY, open ? "1" : "0"); } catch (_) { /* egal */ } }
    if (S.cy) setTimeout(() => { if (S.cy && !S.cy.destroyed()) { S.cy.resize(); if (!S.focus && !noSave) fitView(); } }, 30);
  }

  // ---- Reiter Quellen ----
  // Belege und Kanten je Quelle: bevorzugt die Zahlen des Servers, sonst aus den Evidenzen gezählt
  function sourceStats() {
    const by = new Map();
    for (const r of S.data.relations) for (const ev of r.evidences || []) {
      const o = by.get(ev.source_url) || { ev: 0, rels: new Set() };
      o.ev++; o.rels.add(r.id); by.set(ev.source_url, o);
    }
    return by;
  }
  function avatar(dom) {
    let h = 0;
    for (const c of dom) h = (h * 31 + c.charCodeAt(0)) % 360;
    return el("span", { class: "src-ava", "aria-hidden": "true", text: (dom.replace(/^[^a-z0-9]+/i, "")[0] || "?"),
      style: "--h:" + h });
  }
  function focusSource(url, dom) {
    if (S.focus && S.focus.sourceUrl === url) { clearFocus(false); return; }
    const rels = new Set();
    for (const r of S.data.relations) if ((r.evidences || []).some((ev) => ev.source_url === url)) rels.add(r.id);
    if (!rels.size) return;
    if (!setFocus({ rels, paths: [], sourceUrl: url, peek: false, chipText: "Quelle: " + dom + " · " + plural(rels.size, "Kante", "Kanten") })) toast("Die Kanten dieser Quelle sind ausgeblendet. Prüfe die Filter.");
  }
  function markSources() {
    for (const r of document.querySelectorAll(".src-row")) r.classList.toggle("on", !!S.focus && S.focus.sourceUrl === r.dataset.url);
  }
  function renderSources() {
    const box = $("quellen"); clear(box);
    if (!S.data) return;
    const stats = sourceStats();
    const rows = S.data.sources.map((s) => {
      const st = stats.get(s.url) || { ev: 0, rels: new Set() };
      return { s, dom: domainOf(s.url) || "Quelle", ne: s.n_evidences !== undefined && s.n_evidences !== null ? s.n_evidences : st.ev,
        nr: s.n_relations !== undefined && s.n_relations !== null ? s.n_relations : st.rels.size };
    });
    const good = rows.filter((x) => x.s.ok).sort((a, b) => b.ne - a.ne || b.nr - a.nr);
    const bad = rows.filter((x) => !x.s.ok);
    const doms = new Set(good.map((x) => x.dom));
    box.append(el("div", { class: "q-sum" }, el("b", { text: good.length + " von " + rows.length + " Quellen geladen · " + plural(doms.size, "Domain", "Domains") }),
      el("p", { text: "Die Suche bestimmt, was die Karte zeigen kann (Selection Bias)." })));
    const row = (x) => {
      const ok = !!x.s.ok, url = x.s.url, safe = /^https?:\/\//i.test(url || "");
      const main = el("button", { type: "button", class: "src-main", disabled: !ok || !x.nr,
        title: ok ? (x.nr ? "Kanten dieser Quelle auf der Karte hervorheben" : "Aus dieser Quelle stammt keine Kante") : (x.s.error || "Quelle nicht geladen"),
        "aria-label": "Kanten aus " + x.dom + " hervorheben", onclick: () => focusSource(url, x.dom) },
        avatar(x.dom),
        el("span", { class: "src-txt" },
          el("span", { class: "src-dom" }, x.dom, el("span", { class: "pill " + (ok ? "ok" : "bad"), text: ok ? "geladen" : "Fehler", title: ok ? "" : (x.s.error || "Unbekannter Fehler") })),
          el("span", { class: "src-title", text: x.s.title || "(ohne Titel)" }),
          ok ? el("span", { class: "src-stat", text: x.ne ? plural(x.ne, "Beleg", "Belege") + " · " + plural(x.nr, "Kante", "Kanten") : "keine Belege" })
            : el("span", { class: "src-stat", text: cut(x.s.error || "nicht geladen", 90) })));
      return el("div", { class: "src-row" + (ok ? "" : " failed"), "data-url": url }, main,
        safe ? el("div", { class: "src-foot" }, el("a", { href: url, target: "_blank", rel: "noopener noreferrer", text: "Öffnen ↗" })) : null);
    };
    for (const x of good) box.append(row(x));
    if (bad.length) {
      const d = el("details", { class: "src-bad" }, el("summary", { text: plural(bad.length, "Quelle", "Quellen") + " nicht ladbar" }));
      for (const x of bad) d.append(row(x));
      box.append(d);
    }
    markSources();
  }

  // Anteil der verbundenen Firmen im größten Netz, falls die Statistik der Untersuchung ihn nicht enthält
  function linkedShare() {
    const parent = new Map();
    const find = (x) => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
    const vr = viewRels();
    for (const r of vr) for (const id of [r.subject_id, r.object_id]) if (!parent.has(id)) parent.set(id, id);
    if (!parent.size) return null;
    for (const r of vr) parent.set(find(r.subject_id), find(r.object_id));
    const cnt = new Map();
    for (const id of parent.keys()) { const root = find(id); cnt.set(root, (cnt.get(root) || 0) + 1); }
    return Math.max(...cnt.values()) / parent.size;
  }
  function renderSteps() {
    const box = $("head-steps"); clear(box);
    const steps = S.data.steps || [];
    box.hidden = !steps.length;
    steps.forEach((s, i) => {
      if (i) box.append(el("span", { class: "step-sep", "aria-hidden": "true", text: "·" }));
      const tip = ["Frage: " + s.question, "Datum: " + fmtDate(s.created_at), "Quellen: " + (s.n_sources_ok === null || s.n_sources_ok === undefined ? "-" : s.n_sources_ok),
        (s.kind === "extend" ? "Neue Kanten: " : "Kanten: ") + (s.n_new_relations === null || s.n_new_relations === undefined ? "-" : s.n_new_relations), "Kosten: " + cents(s.cost_usd)].join("\n");
      box.append(el("button", { type: "button", class: "step-chip" + (s.kind === "extend" ? " ext" : ""), "data-step": s.id, title: tip,
        text: s.kind === "extend" ? "+ " + cut(s.question, 30) : "Start", onclick: () => focusStep(s) }));
    });
    updateTlBtn();
  }
  function focusStep(s) {
    if (S.focus && S.focus.stepId === s.id) { clearFocus(false); return; }
    const mine = (sid) => (s.kind === "extend" ? sid === s.id : sid === null || sid === undefined || sid === s.id);
    const rels = new Set(S.data.relations.filter((r) => mine(r.step_id)).map((r) => r.id));
    const nodes = new Set(S.data.entities.filter((e) => mine(e.step_id)).map((e) => e.id));
    setFocus({ rels, nodes, paths: [], stepId: s.id, peek: false,
      chipText: (s.kind === "extend" ? "Neu in diesem Schritt" : "Ausgangskarte") + " · " + plural(rels.size, "Kante", "Kanten") });
  }

    function cyStyles() {
    const nodeStyles = Object.entries(TYPE_STYLE).map(([t, s]) => ({
      selector: 'node[type = "' + t + '"]', style: { "background-color": s.color, shape: s.shape } }));
    // Präsentationsmodus (Beamer): größere Beschriftung, dickere Kanten, etwas größere Knoten
    const pm = isPresent();
    const nodeSize = pm ? (n) => n.data("size") * 1.12 : "data(size)";
    const edgeW1 = pm ? (e) => e.data("w") * 1.45 : "data(w)";
    const edgeW2 = pm ? (e) => e.data("wh") * 1.3 : "data(wh)";
    return [
        { selector: "node", style: { label: "data(name)", "font-size": pm ? 19 : 13, "font-weight": pm ? 600 : 500, color: P.label, "text-valign": "bottom", "text-margin-y": pm ? 7 : 5,
          "min-zoomed-font-size": pm ? 11 : 6, "text-wrap": "wrap", "text-max-width": pm ? 150 : 100, width: nodeSize, height: nodeSize, "background-color": P.grey,
          "border-width": 2, "border-color": P.nodeBorder, "text-outline-color": P.outline, "text-outline-width": 3, "text-outline-opacity": 1, opacity: "data(op)" } },
        ...nodeStyles,
        { selector: "edge", style: { width: edgeW1, "curve-style": "bezier", "target-arrow-shape": "triangle", "arrow-scale": pm ? 1.1 : 0.8,
          label: "data(label)", "font-size": pm ? 15 : 10, color: P.edgeTxt, "text-rotation": "autorotate", "text-background-color": P.edgeBg,
          "text-background-opacity": 0.95, "text-background-padding": 2, "text-background-shape": "roundrectangle", "text-opacity": 0, "min-zoomed-font-size": pm ? 10 : 7,
          "line-color": STATUS.belegt.edge, "target-arrow-color": STATUS.belegt.edge, opacity: "data(eop)" } },
        { selector: 'edge[status = "belegt_unscharf"]', style: { "line-color": STATUS.belegt_unscharf.edge, "target-arrow-color": STATUS.belegt_unscharf.edge } },
        { selector: 'edge[status = "unbelegt"]', style: { "line-style": "dashed", "line-color": STATUS.unbelegt.edge, "target-arrow-color": STATUS.unbelegt.edge } },
        { selector: "node, edge", style: { "transition-property": "underlay-opacity, underlay-padding, opacity", "transition-duration": reduced() ? "0ms" : "300ms" } },
        { selector: "edge.g2bad", style: { "underlay-color": P.badLine, "underlay-opacity": 0.2, "underlay-padding": 4,
          "source-label": "⚠", "source-text-offset": 20, "source-text-opacity": 1, "source-text-rotation": "none", color: P.bad } },
        { selector: "edge.conflict", style: { "underlay-color": P.badLine, "underlay-opacity": 0.3, "underlay-padding": 5, color: P.bad } },
        { selector: "edge.rejected", style: { opacity: 0.25 } },
        { selector: "node.hub", style: { "min-zoomed-font-size": 0, "font-size": pm ? 24 : 15, "font-weight": pm ? 700 : 600, "text-outline-width": 4 } },
        { selector: "node.inq", style: { "underlay-color": ACC, "underlay-opacity": 0.22, "underlay-padding": 6, "underlay-shape": "ellipse" } },
        { selector: "node.bundle", style: { "background-color": P.bundleBg, "border-color": P.bundleBd, "border-width": 1.6, "border-style": "dashed", label: "data(name)", "font-size": pm ? 16 : 12,
          "font-weight": 600, color: P.bundleTx, "min-zoomed-font-size": 0, opacity: 1, "text-outline-width": 3 } },
        { selector: "node.bundle.open", style: { width: 16, height: 16, "background-color": P.bundleOpen, "font-size": 11, "font-weight": 500 } },
        { selector: "edge.bedge", style: { width: 1.3, "line-color": P.bedge, "target-arrow-shape": "none", "line-style": "dotted", label: "", opacity: 1 } },
        { selector: "node.newer", style: { "border-color": "#d97706", "border-width": 4 } },
        { selector: "node.newold", style: { "border-color": "#f0b45a", "border-width": 3 } },
        { selector: "edge.newer", style: { "underlay-color": "#f59e0b", "underlay-opacity": 0.14, "underlay-padding": 2 } },
        { selector: ".pulse", style: { "underlay-shape": "ellipse", "underlay-color": "#f59e0b", "underlay-opacity": 0.75, "underlay-padding": 14 } },
        { selector: ".hvfade", style: { opacity: 0.32 } },
        { selector: ".faded", style: { opacity: 0.12, "underlay-opacity": 0.03 } },
        { selector: ".dim", style: { opacity: 0.07, "text-opacity": 0, "underlay-opacity": 0 } },
        { selector: ".sdim", style: { opacity: 0.08, "text-opacity": 0, "underlay-opacity": 0, "source-text-opacity": 0 } },
        { selector: "node.sn", style: { opacity: 0.7, "text-opacity": 1, "min-zoomed-font-size": 0 } },
        { selector: "node.sv", style: { opacity: 1, "text-opacity": 1, "border-color": ACC, "border-width": 3.5, "z-index": 20, "min-zoomed-font-size": 0 } },
        { selector: "edge.sv", style: { opacity: 1, "text-opacity": 1, "line-color": ACC, "target-arrow-color": ACC, "line-style": "solid", width: 4.2, "z-index": 25, "arrow-scale": 1.05 } },
        { selector: "edge.sdraw", style: { opacity: 1, "text-opacity": 1, "line-style": "solid", width: 4.4, "z-index": 28, "arrow-scale": 1.05, "target-arrow-color": TRACK, "line-color": TRACK } },
        { selector: "node.sc", style: { opacity: 1, "text-opacity": 1, "underlay-color": "#f59e0b", "underlay-opacity": 0.55, "underlay-padding": 13, "underlay-shape": "ellipse", "z-index": 40, "min-zoomed-font-size": 0 } },
        { selector: "edge.fo", style: { opacity: 1, width: edgeW2, "text-opacity": 1, "z-index": 20, "underlay-color": ACC, "underlay-opacity": 0.14, "underlay-padding": 5 } },
        { selector: "node.fn", style: { opacity: 1, "border-color": ACC, "border-width": 3.5, "z-index": 20, "min-zoomed-font-size": 0 } },
        { selector: "edge.pe", style: { width: 5, "line-color": ACC, "target-arrow-color": ACC, "line-style": "dashed", "line-dash-pattern": [9, 5],
          "arrow-scale": 1.1, "z-index": 30, opacity: 1, "text-opacity": 1 } },
        { selector: ".pv", style: { "underlay-shape": "ellipse", "underlay-color": "#f59e0b", "underlay-opacity": 0.6, "underlay-padding": 9, "z-index": 40, opacity: 1 } },
        { selector: ".fhide", style: { display: "none" } },
        { selector: "node:selected, edge:selected", style: { "overlay-color": ACC, "overlay-opacity": 0.16, "overlay-padding": 6 } },
        { selector: ".hl", style: { opacity: 1 } },
        { selector: "edge.rejected.hl", style: { opacity: 0.5 } },
        { selector: "edge.hl, edge.hover, edge:selected", style: { "text-opacity": 1, "z-index": 10 } },
        { selector: "edge.hl", style: { width: edgeW2 } },
        { selector: ".tlhide", style: { opacity: 0, "text-opacity": 0, "underlay-opacity": 0, "source-text-opacity": 0, events: "no" } },
    ];
  }
  function renderMap(opts) {
    opts = opts || {};
    const prev = opts.prev || null;
    stopTimelapse(true); stopStory(true); stopFlow(); S.focus = null; $("focus-chip").hidden = true; hideTip();
    clearTimeout(S.pulseT);
    const { entities, relations } = S.data;
    $("empty").hidden = entities.length > 0;
    if (!$("empty").hidden || $("empty").dataset.kind) $("empty").dataset.kind = "";
    if (S.cy) { S.cy.destroy(); S.cy = null; }
    if (!entities.length) { showEmptyHint("none"); return; }
    const deg = S.deg;
    const extSteps = (S.data.steps || []).filter((x) => x.kind === "extend");
    S.extIds = new Set(extSteps.map((x) => x.id));
    const latest = extSteps.length ? Math.max(...extSteps.map((x) => x.id)) : null;
    const newCls = (sid) => (sid && S.extIds.has(sid) ? (sid === latest ? "newer" : "newold") : "");
    const els = [];
    // Die 12 am stärksten vernetzten Knoten zeigen ihren Namen immer, auch weit herausgezoomt (Beamer, 1366 px)
    const hubIds = new Set([...deg.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12).filter((x) => x[1] >= 3).map((x) => x[0]));
    for (const e of entities) {
      const inq = S.inq.has(e.id), rel = S.entRel.get(e.id);
      const cls = [newCls(e.step_id), hubIds.has(e.id) || inq ? "hub" : "", inq ? "inq" : ""].filter(Boolean).join(" ");
      const f = isNum(rel) ? 0.82 + 0.28 * rel : 1;
      const n = { data: { id: "e" + e.id, name: e.name, type: e.type, size: (26 + Math.min(deg.get(e.id) || 0, 12) * 3.2) * f, op: inq ? 1 : opOf(rel) }, classes: cls };
      if (prev && prev.pos[e.id]) n.position = { x: prev.pos[e.id].x, y: prev.pos[e.id].y };
      els.push(n);
    }
    for (const r of relations) {
      els.push({ data: { id: "k" + r.id, source: "e" + r.subject_id, target: "e" + r.object_id, status: r.status,
        label: edgeLabel(r), eop: opOf(r.relevance), w: edgeW(r), wh: edgeW(r) + 1.2 }, classes: (edgeClasses(r) + " " + newCls(r.step_id)).trim() });
    }
    for (const b of S.bundles.values()) {
      els.push({ data: { id: "b" + b.key, name: bundleLabel(b, b.ids.length), bundle: true, size: 38 + Math.min(b.ids.length, 30) * 0.8 }, classes: "bundle" + (b.open ? " open" : "") });
      els.push({ data: { id: "bk" + b.key, source: "e" + b.hub, target: "b" + b.key }, classes: "bedge" });
    }
    S.cy = cytoscape({
      container: $("cy"), elements: els, wheelSensitivity: 0.3, minZoom: 0.15, maxZoom: 3,
      style: cyStyles(),
      layout: { name: "preset" },
      zoom: prev && prev.vp ? prev.vp.zoom : 1, pan: prev && prev.vp ? prev.vp.pan : { x: 0, y: 0 },
    });
    window.__cy = S.cy; // Debug-Referenz für den E2E-Test
    // Hub-Namen wachsen beim Herauszoomen mit, damit sie lesbar bleiben (Bildschirmgröße ca. 11 px)
    // Gedrosselt (ein Durchlauf je Frame) und direkt an den Elementen, ohne die Stylesheet-Regeln zu vermehren
    const cyNow = S.cy;
    let hubRaf = 0;
    const hubFontNow = () => {
      if (cyNow.destroyed()) return;
      const z = cyNow.zoom(), pm = isPresent();
      const fs = pm ? Math.max(20, Math.min(56, 16 / z)) : Math.max(13, Math.min(42, 11 / z)), bs = pm ? Math.max(16, Math.min(46, 14 / z)) : Math.max(12, Math.min(38, 10.5 / z));
      cyNow.batch(() => { cyNow.nodes(".hub").style("font-size", fs); cyNow.nodes(".bundle").style("font-size", bs); });
    };
    const hubFont = () => { if (hubRaf) return; hubRaf = requestAnimationFrame(() => { hubRaf = 0; hubFontNow(); }); };
    cyNow.on("zoom", hubFont); hubFontNow();
    S.hubFontNow = hubFontNow;
    S.cy.on("mouseover", "edge[status]", (ev) => { ev.target.addClass("hover"); showTip(ev, edgeTip(ev.target)); });
    S.cy.on("mouseout", "edge[status]", (ev) => { ev.target.removeClass("hover"); hideTip(); });
    S.cy.on("mouseover", "node", (ev) => { showTip(ev, nodeTip(ev.target)); hoverNode(ev.target, true); });
    S.cy.on("mouseout", "node", (ev) => { hideTip(); hoverNode(ev.target, false); });
    S.cy.on("mousemove", "node, edge[status]", (ev) => moveTip(ev));
    S.cy.on("zoom pan drag", hideTip);
    S.cy.on("tap", "node[type]", (ev) => { if (S.story) return; hoverNode(null); highlightNode(ev.target); showNode(ev.target.data("id").slice(1)); });
    S.cy.on("tap", "node.bundle", (ev) => { if (S.story) return; hideTip(); const b = S.bundles.get(ev.target.id().slice(1)); if (b) setBundle(b, !b.open); });
    S.cy.on("tap", "edge[status]", (ev) => { if (S.story) return; hoverNode(null); selectEdge(parseInt(ev.target.id().slice(1), 10), false); });
    S.cy.on("tap", (ev) => { if (!S.story && ev.target === S.cy) { resetHighlight(); if (!S.focus) clearPeek(); } });
    S.cy.resize();
    if (prev && Object.keys(prev.pos).length) {
      // Bündelknoten in den Schwerpunkt ihrer Blätter setzen, bestehende Knoten bleiben stehen
      for (const b of S.bundles.values()) {
        const ps = b.ids.map((id) => prev.pos[id]).filter(Boolean), hp = prev.pos[b.hub];
        const bn = S.cy.getElementById("b" + b.key);
        if (ps.length) bn.position({ x: ps.reduce((a, p) => a + p.x, 0) / ps.length, y: ps.reduce((a, p) => a + p.y, 0) / ps.length });
        else if (hp) bn.position({ x: hp.x + 80, y: hp.y + 30 });
      }
      applyFilters();
      const fresh = entities.filter((e) => !prev.pos[e.id]).map((e) => e.id);
      placeNewNodes(fresh, prev.pos);
      S.cy.resize();
      const vis = S.cy.elements().not(".fhide");
      if (vis.nonempty()) S.cy.animate({ fit: { eles: vis, padding: 36 }, duration: reduced() ? 0 : 600, easing: "ease-in-out-cubic" });
      const fe = S.cy.nodes("[type]").filter((n) => !prev.ents.has(Number(n.id().slice(1))))
        .union(S.cy.edges("[status]").filter((e) => !prev.rels.has(Number(e.id().slice(1)))));
      pulseNew(fe);
    } else {
      // Layout über alle Netze (auch die ausgeblendeten Inseln), damit sie beim Einblenden schon an ihrem Platz stehen
      // Alle Typ-Knoten mitlayouten, auch Knoten ohne Kante (sonst liegen sie bei 0,0, sobald „ohne Kante ausblenden“ aus ist)
      const core = S.core, iso = S.hideIso; S.core = false; S.hideIso = false; applyFilters();
      layoutComponents();
      // Knoten, die nur an fraglichen Kanten hängen, sind ausgeblendet und noch ungesetzt: neben ihre Nachbarn legen
      const late = S.cy.nodes("[type]").filter((n) => n.hasClass("fhide") && !S.hidden.type.has(n.data("type")) && !S.bundleOf.has(Number(n.id().slice(1)))
        && n.connectedEdges("[status]").nonempty());
      if (late.nonempty()) {
        const pos = {};
        S.cy.nodes("[type]").not(late).not(".fhide").forEach((n) => { pos[n.id().slice(1)] = { x: n.position().x, y: n.position().y }; });
        placeNewNodes(late.map((n) => Number(n.id().slice(1))), pos);
      }
      S.core = core; S.hideIso = iso; applyFilters();
      fitView();
      setTimeout(fitView, 60);
    }
    updateCoreRow();
    updateEmptyHint();
    updateTlBtn();
    const cyEl = $("cy");  // Karte blendet sanft ein (ohne Animation sofort sichtbar)
    cyEl.classList.remove("cy-in"); void cyEl.offsetWidth; cyEl.classList.add("cy-in");
  }
  // Hover: Nachbarn eines Knotens dezent hervorheben, der Rest tritt leicht zurück
  function hoverNode(n, on) {
    if (!S.cy || S.cy.destroyed()) return;
    S.cy.elements(".hvfade").removeClass("hvfade");
    if (!on || !n || S.focus || S.story || S.cy.elements(".faded").nonempty() || n.hasClass("bundle")) return;
    S.cy.elements().not(n.closedNeighborhood()).not(".fhide").addClass("hvfade");
  }
  // ---- Tooltip auf der Karte ----
  function ensureTip() {
    let t = $("tip");
    if (!t) { t = el("div", { id: "tip", class: "map-tip", role: "tooltip", hidden: true }); $("map-wrap").append(t); }
    return t;
  }
  function nodeTip(n) {
    if (n.hasClass("bundle")) {
      const b = S.bundles.get(n.id().slice(1));
      return b ? [el("strong", { text: b.ids.length + " " + (PLUR_TYPE[b.type] || "Knoten") + " an " + entName(b.hub) }), el("span", { text: b.open ? "Klick klappt wieder zu" : "Klick klappt auf" })] : null;
    }
    const id = Number(n.id().slice(1)), e = entityById(id);
    if (!e) return null;
    const ts = TYPE_STYLE[e.type];
    return [el("strong", { text: e.name }), el("span", { text: (ts ? ts.label : e.type) + " · " + plural(S.deg.get(id) || 0, "Verbindung", "Verbindungen") })];
  }
  function edgeTip(e) {
    const r = relById(parseInt(e.id().slice(1), 10));
    if (!r) return null;
    const nd = domCount(r), v = verdictOf(r);
    return [el("strong", { text: sentenceText(r) }), el("span", { text: statusPlain(r) + " · " + plural(nd, "Domain", "Domains") }),
      v ? el("span", { class: "tip-g2 " + G2[v].cls, text: "KI-Prüfung: " + G2[v].label + (r.verify_issue && G2_ISSUE[r.verify_issue] && v !== "traegt" ? " (" + G2_ISSUE[r.verify_issue] + ")" : "") }) : null,
      r.zeitbezug === "historisch" ? el("span", { class: "tip-time", text: "früher: Beziehung beendet" }) : null].filter(Boolean);
  }
  function showTip(ev, kids) {
    if (!kids) return;
    const t = ensureTip(); clear(t); t.append(...kids); t.hidden = false; moveTip(ev);
  }
  function moveTip(ev) {
    const t = $("tip");
    if (!t || t.hidden || !ev.renderedPosition) return;
    const w = $("map-wrap").clientWidth, h = $("map-wrap").clientHeight;
    let x = ev.renderedPosition.x + 14, y = ev.renderedPosition.y + 16;
    if (x + t.offsetWidth > w - 8) x = ev.renderedPosition.x - t.offsetWidth - 14;
    if (y + t.offsetHeight > h - 8) y = ev.renderedPosition.y - t.offsetHeight - 12;
    t.style.left = Math.max(6, x) + "px"; t.style.top = Math.max(6, y) + "px";
  }
  function hideTip() { const t = $("tip"); if (t) t.hidden = true; }
  // Neue Knoten um ihre Nachbarn setzen, bestehende bleiben stehen
  function placeNewNodes(newIds, pos) {
    const P = new Map();
    for (const [id, p] of Object.entries(pos)) P.set(Number(id), { x: p.x, y: p.y });
    if (!P.size) return;
    const adj = new Map();
    const link = (a, b) => { if (!adj.has(a)) adj.set(a, new Set()); adj.get(a).add(b); };
    for (const r of S.data.relations) { link(r.subject_id, r.object_id); link(r.object_id, r.subject_id); }
    let sx = 0, sy = 0, x2 = -Infinity, y1 = Infinity, y2 = -Infinity;
    for (const p of P.values()) { sx += p.x; sy += p.y; x2 = Math.max(x2, p.x); y1 = Math.min(y1, p.y); y2 = Math.max(y2, p.y); }
    const cx = sx / P.size, cy0 = sy / P.size;
    const remaining = new Set(newIds);
    let seed = 0;
    while (remaining.size) {
      let pick = null, bestN = -1;
      for (const id of remaining) {
        const k = [...(adj.get(id) || [])].filter((n) => P.has(n)).length;
        if (k > bestN) { bestN = k; pick = id; }
      }
      const nb = [...(adj.get(pick) || [])].filter((n) => P.has(n)).map((n) => P.get(n));
      let ax, ay, radii;
      if (nb.length) {
        ax = nb.reduce((a, p) => a + p.x, 0) / nb.length; ay = nb.reduce((a, p) => a + p.y, 0) / nb.length;
        const r0 = nb.length === 1 ? 95 : 50; radii = [r0, r0 * 1.4, r0 * 1.9, r0 * 2.5];
      } else { ax = x2 + 170; ay = (y1 + y2) / 2 + (seed++ % 5 - 2) * 40; radii = [0, 70, 140, 210]; }
      let best = null, bestS = -Infinity;
      for (const rad of radii) {
        for (let k = 0; k < (rad ? 24 : 1); k++) {
          const ang = (k / 24) * Math.PI * 2 + pick * 0.7;
          const x = ax + rad * Math.cos(ang), y = ay + rad * Math.sin(ang);
          let md = Infinity;
          for (const p of P.values()) md = Math.min(md, Math.hypot(p.x - x, p.y - y));
          const sc = Math.min(md, 62) * 3 + 0.04 * Math.hypot(x - cx, y - cy0) - rad * 0.15;
          if (sc > bestS) { bestS = sc; best = { x, y }; }
        }
      }
      P.set(pick, best);
      S.cy.getElementById("e" + pick).position(best);
      remaining.delete(pick);
    }
  }
  function pulseNew(eles) {
    if (!eles || eles.empty()) return;
    eles.addClass("pulse");
    if (reduced()) { S.pulseT = setTimeout(() => eles.removeClass("pulse"), 4000); return; }
    let n = 0;
    const tick = () => {
      if (!S.cy || S.cy.destroyed()) return;
      if (++n >= 8) { eles.removeClass("pulse"); return; }
      eles.toggleClass("pulse");
      S.pulseT = setTimeout(tick, 500);
    };
    S.pulseT = setTimeout(tick, 500);
  }
  // Jede Komponente einzeln mit cose layouten, die größte in die Mitte, kleinere abwechselnd links und rechts stapeln
  function layoutComponents() {
    const comps = S.cy.elements().not(".fhide").components().sort((x, y) => y.nodes().length - x.nodes().length);
    const boxes = comps.map((c) => {
      const f = Math.min(2.4, Math.max(1, Math.sqrt(c.nodes().length / 22)));  // große Komponenten brauchen mehr Luft
      const hub = c.nodes().maxDegree(false) >= 20 ? 2.2 : 1;  // Knoten mit sehr vielen Kanten brauchen einen weiten Ring
      c.layout({ name: "cose", animate: false, randomize: true, fit: false, nodeRepulsion: () => 16000 * f * f * hub, idealEdgeLength: () => 115 * f * (hub > 1 ? 1.35 : 1),
        edgeElasticity: () => 100, nodeOverlap: 40, gravity: 0.6, numIter: 2500, padding: 10 }).run();
      return c.boundingBox({ includeLabels: true });
    });
    if (!comps.length) return;
    const GAP = 28;
    const move = (c, bb, cx, cy) => c.nodes().positions((n) => {
      const p = n.position();
      return { x: p.x - (bb.x1 + bb.x2) / 2 + cx, y: p.y - (bb.y1 + bb.y2) / 2 + cy };
    });
    move(comps[0], boxes[0], 0, 0);
    // Kleine Inseln beidseitig stapeln und dicht an die Außenkontur der Hauptkomponente schieben
    const mainNodes = comps[0].nodes().map((n) => n.position());
    const cols = [{ h: 0, items: [], x: -1 }, { h: 0, items: [], x: 1 }];
    for (let i = 1; i < comps.length; i++) {
      const col = cols[0].h <= cols[1].h ? cols[0] : cols[1];
      const bb = boxes[i];
      col.items.push({ c: comps[i], bb, h: bb.y2 - bb.y1, w: bb.x2 - bb.x1 });
      col.h += bb.y2 - bb.y1 + GAP;
    }
    for (const col of cols) {
      let y = -(col.h - GAP) / 2;
      for (const it of col.items) {
        const y1 = y - 40, y2 = y + it.h + 40;
        let edge = 0, any = false;
        for (const p of mainNodes) {
          if (p.y < y1 || p.y > y2) continue;
          const ext = col.x * p.x + 60;  // 60 px für Beschriftung und Knotenradius
          if (!any || ext > edge) { edge = ext; any = true; }
        }
        if (!any) edge = Math.max(...mainNodes.map((p) => col.x * p.x)) * 0.6;
        move(it.c, it.bb, col.x * (edge + GAP + it.w / 2), y + it.h / 2);
        y += it.h + GAP;
      }
    }
  }
  function resetHighlight() {
    if (!S.cy) return;
    S.cy.elements().removeClass("faded hl").unselect();
  }
  function highlightNode(n) {
    resetHighlight();
    if (S.focus && n.hasClass("dim")) clearFocus(true);
    if (S.focus) { n.select(); return; }
    const hood = n.closedNeighborhood();
    S.cy.elements().not(hood).addClass("faded");
    hood.addClass("hl");
    n.select();
  }
  function highlightEdge(e) {
    resetHighlight();
    if (S.focus && e.hasClass("dim")) clearFocus(true);
    if (S.focus) { e.select(); return; }
    const keep = e.connectedNodes().union(e);
    S.cy.elements().not(keep).addClass("faded");
    keep.addClass("hl");
    e.select();
  }

  // ---- Fokus-Modus: Antwort, Pfade und Schritte auf der Karte ----
  function stopFlow() {
    if (S.flow) cancelAnimationFrame(S.flow);
    S.flow = null;
  }
  function startFlow() {
    stopFlow();
    if (!S.cy || reduced()) return;
    const pe = S.cy.edges(".pe");
    if (pe.empty()) return;
    let off = 0, last = 0;
    const step = (t) => {
      if (!S.cy || S.cy.destroyed() || !S.focus) return;
      if (t - last > 40) { last = t; off = (off - 1.3) % 14; pe.style("line-dash-offset", off); }
      S.flow = requestAnimationFrame(step);
    };
    S.flow = requestAnimationFrame(step);
  }
  function markStepChips() {
    markBriefBtns();
    for (const c of document.querySelectorAll(".step-chip")) c.classList.toggle("on", !!S.focus && S.focus.stepId === Number(c.dataset.step));
    markSources();
  }
  function setFocus(spec) {
    if (!S.cy) return false;
    stopTimelapse(true);
    clearPreview();
    clearFocus(true);
    // Betroffene Elemente aus Inseln und Bündeln holen
    const need = new Set(spec.nodes || []);
    for (const rid of [...(spec.rels || []), ...(spec.paths || []).flat()]) { const r = relById(rid); if (r) { need.add(r.subject_id); need.add(r.object_id); } }
    reveal(need);
    // Kanten der Antwort oder des Pfads zeigen, auch wenn sie in der Ansicht Verlässlich als fraglich ausgeblendet sind
    const allRids = [...new Set([...(spec.rels || []), ...(spec.paths || []).flat()])];
    if (spec.peek !== false) {
      let pk = false;
      for (const rid of allRids) { const r = relById(rid); if (r && viewHidden(r)) { S.peek.add(r.id); if (firmEdge(r)) { S.peekN.add(r.subject_id); S.peekN.add(r.object_id); } pk = true; } }
      for (const id of spec.nodes || []) { if (!S.peekN.has(id)) { S.peekN.add(id); pk = true; } }
      if (pk) applyFilters();
    }
    let edges = S.cy.collection(), nodes = S.cy.collection(), pe = S.cy.collection();
    for (const rid of spec.rels || []) {
      const e = S.cy.getElementById("k" + rid);
      if (e.nonempty() && !e.hasClass("fhide")) { edges = edges.union(e); nodes = nodes.union(e.connectedNodes()); }
    }
    for (const p of spec.paths || []) for (const rid of p) { const e = S.cy.getElementById("k" + rid); if (e.nonempty()) pe = pe.union(e); }
    for (const id of spec.nodes || []) { const n = S.cy.getElementById("e" + id); if (n.nonempty() && !n.hasClass("fhide")) nodes = nodes.union(n); }
    if (nodes.empty()) return false;
    const keep = edges.union(nodes);
    S.cy.batch(() => {
      S.cy.elements().not(keep).not(".fhide").addClass("dim");
      edges.addClass("fo"); nodes.addClass("fn"); pe.addClass("pe");
    });
    S.focus = Object.assign({}, spec, { nEdges: edges.length, nPaths: (spec.paths || []).length });
    const nFragl = allRids.filter((rid) => { const r = relById(rid); return r && questionable(r) && !S.hidden.pred.has(r.predicate); }).length;
    $("focus-text").textContent = (spec.chipText || ((spec.title || "Antwort auf der Karte") + " · " + plural(edges.length, "Kante", "Kanten")
      + (S.focus.nPaths ? " · " + plural(S.focus.nPaths, "Pfad", "Pfade") : ""))) + (spec.peek !== false && nFragl ? " · " + nFragl + " fraglich" : "");
    $("focus-chip").hidden = false;
    markStepChips();
    if (spec.noZoom) {
      // zwei weit entfernte Knoten: nicht hinzoomen, sondern die ganze Karte zeigen
      S.cy.resize();
      const vis = S.cy.elements().not(".fhide");
      if (vis.nonempty()) S.cy.animate({ fit: { eles: vis, padding: 40 }, duration: reduced() ? 0 : 550, easing: "ease-in-out-cubic" });
    } else zoomToEles(keep, 90, 1.3);  // nicht über Zoomstufe 1.3 hinaus
    startFlow();
    return true;
  }
  function clearFocus(silent) {
    clearPreview();
    if (!S.focus) return;
    stopFlow();
    S.focus = null;
    if (S.cy) {
      S.cy.elements().removeClass("dim fo fn pe");
      S.cy.edges().removeStyle("line-dash-offset");
    }
    $("focus-chip").hidden = true;
    markStepChips();
    for (const b of document.querySelectorAll("#answers .show-map")) b.setAttribute("aria-pressed", "false");
    if (!silent) clearPeek();
    if (!silent && S.cy) {
      S.cy.resize();
      const vis = S.cy.elements().not(".fhide");
      if (vis.nonempty()) S.cy.animate({ fit: { eles: vis, padding: 36 }, duration: reduced() ? 0 : 450, easing: "ease-in-out-cubic" });
    }
  }
  function tokensOf(text) {
    const out = [], re = /\[([KA]\d+(?:\s*[,;]\s*[KA]\d+)*)\]/g;
    let m;
    while ((m = re.exec(String(text || "")))) out.push(...m[1].split(/[,;]/).map((x) => x.trim()));
    return out;
  }
  function relsForRefs(tokens) {
    const K = new Set(), A = new Set();
    for (const t of tokens) (t[0] === "K" ? K : A).add(parseInt(t.slice(1), 10));
    const out = new Set();
    for (const r of S.data.relations) {
      if (K.has(r.id)) out.add(r.id);
      else if (A.size && r.evidences.some((ev) => A.has(ev.chunk_id))) out.add(r.id);
    }
    return out;
  }
  function previewRefs(tokens) {
    clearPreview();
    if (!S.cy || !tokens || !tokens.length) return;
    const rels = relsForRefs(tokens);
    let eles = S.cy.collection();
    for (const rid of rels) { const e = S.cy.getElementById("k" + rid); if (e.nonempty()) eles = eles.union(e).union(e.connectedNodes()); }
    if (eles.empty()) return;
    S.cy.batch(() => {
      if (!S.focus) S.cy.elements().not(eles).not(".fhide").addClass("dim pvdim");
      eles.addClass("pv");
    });
  }
  function clearPreview() {
    if (!S.cy || S.cy.destroyed()) return;
    S.cy.batch(() => { S.cy.elements(".pvdim").removeClass("dim pvdim"); S.cy.elements(".pv").removeClass("pv"); });
  }
  function focusAnswer(q) {
    if (!S.data || !S.cy) return;
    const rels = relsForRefs(tokensOf(q.answer));
    const paths = (q.paths || []).filter((p) => p.length && p.every((id) => relById(id)));
    for (const p of paths) for (const id of p) rels.add(id);
    if (!rels.size || !setFocus({ rels, paths, src: q, title: "Antwort auf der Karte" })) clearFocus(true);
  }
  function setAnswerFocus(q) {
    focusAnswer(q);
    for (const b of document.querySelectorAll("#answers .show-map")) b.setAttribute("aria-pressed", String(b._rec === q));
  }
  function centerEdge(relId) {
    if (!S.cy) return;
    const r0 = relById(relId);
    if (r0) reveal([r0.subject_id, r0.object_id]);
    const e = S.cy.getElementById("k" + relId);
    if (e.empty()) return;
    S.cy.elements().unselect(); e.select();
    S.cy.animate({ center: { eles: e.connectedNodes().union(e) } }, { duration: reduced() ? 0 : 250 });
  }
  function centerNode(entId) {
    if (!S.cy) return;
    reveal([Number(entId)]);
    const n = S.cy.getElementById("e" + entId);
    if (n.empty()) return;
    S.cy.elements().unselect(); n.select();
    S.cy.animate({ center: { eles: n } }, { duration: reduced() ? 0 : 250 });
  }

  // ---- Lagebild (Analysten-Zusammenfassung mit Belegpflicht) ----
  function sparkIcon(size) {
    const ns = "http://www.w3.org/2000/svg";
    const s = document.createElementNS(ns, "svg");
    s.setAttribute("viewBox", "0 0 20 20"); s.setAttribute("width", size || 16); s.setAttribute("height", size || 16); s.setAttribute("aria-hidden", "true");
    const g = document.createElementNS(ns, "g");
    g.setAttribute("fill", "none"); g.setAttribute("stroke", "currentColor"); g.setAttribute("stroke-width", "1.7"); g.setAttribute("stroke-linecap", "round"); g.setAttribute("stroke-linejoin", "round");
    for (const d of ["M8.5 3 10 7.6l4.5 1.6-4.5 1.6L8.5 15.4 7 10.8 2.5 9.2 7 7.6z", "M15.5 2.5v3M14 4h3M15.5 13.5v3M14 15h3"]) { const p = document.createElementNS(ns, "path"); p.setAttribute("d", d); g.append(p); }
    s.append(g);
    return s;
  }
  function briefShell(...kids) {
    const box = $("brief"); clear(box);
    box.append(el("div", { class: "brief-bar" }, el("span", { class: "brief-tag" }, sparkIcon(15), " Lagebild"),
      el("button", { type: "button", class: "btn icon ghost brief-close", "aria-label": "Lagebild schließen", title: "Schließen (Esc)", onclick: () => closeBrief(), text: "×" })));
    box.append(el("div", { class: "brief-scroll" }, kids.flat()));
    box.hidden = false;
  }
  function closeBrief(silent) {
    S.briefReq = (S.briefReq || 0) + 1;
    const box = $("brief");
    if (box) box.hidden = true;
    if (S.focus && S.brief && S.focus.src === S.brief) clearFocus(!!silent);
    S.brief = null;
    const b = $("brief-btn"); if (b) b.setAttribute("aria-expanded", "false");
  }
  function markBriefBtns() {
    for (const b of document.querySelectorAll("#brief .brief-show")) b.setAttribute("aria-pressed", String(!!(S.focus && S.brief && S.focus.src === S.brief && S.focus.briefKey === b.dataset.key)));
  }
  function showBriefEdges(key, edges, label) {
    if (!S.cy || !S.brief) return;
    const rels = new Set(edges.filter((id) => relById(id)));
    if (!rels.size || !setFocus({ rels, paths: [], src: S.brief, briefKey: key, peek: true, chipText: label + " · " + plural(rels.size, "Beleg", "Belege") })) {
      clearFocus(true); toast("Diese Kanten sind ausgeblendet. Prüfe die Filter.");
    }
    markBriefBtns();
  }
  function renderBrief(b) {
    S.brief = b;
    let n = 0;
    const delay = () => ({ style: "--i:" + (n++) });
    const showBtn = (key, edges, label, text) => el("button", { type: "button", class: "btn small brief-show", "data-key": key, "aria-pressed": "false",
      title: "Hebt genau diese Kanten auf der Karte hervor", onclick: () => showBriefEdges(key, edges, label) }, text);
    const sec = (title, kids, cls) => el("section", { class: "brief-sec " + (cls || "") }, el("h4", { text: title }), kids);
    const parts = [el("h3", Object.assign({ class: "brief-head in" }, delay()), b.headline)];
    if ((b.findings || []).length) parts.push(sec("Kernaussagen", b.findings.map((f, i) => el("div", Object.assign({ class: "brief-card in" }, delay()),
      el("span", { class: "no", text: String(i + 1) }),
      el("div", { class: "bc-body" }, el("p", { text: f.text }), showBtn("f" + i, f.edges, "Kernaussage " + (i + 1), "Belege zeigen (" + f.edges.length + ")"))))));
    if ((b.players || []).length) parts.push(sec("Schlüsselakteure", el("div", { class: "brief-chips" }, b.players.map((p) =>
      el("button", Object.assign({ type: "button", class: "brief-chip player in", title: "Knoten auf der Karte wählen", onclick: () => focusEntity(p.entity_id) }, delay()),
        el("b", { text: p.name }), " · ", el("span", { text: p.role }))))));
    if ((b.connections || []).length) parts.push(sec("Versteckte Verbindungen", b.connections.map((c, i) => el("div", Object.assign({ class: "brief-card conn in" }, delay()),
      el("span", { class: "no" }, sparkIcon(12)),
      el("div", { class: "bc-body" }, el("p", { text: c.text }), showBtn("c" + i, c.edges, "Versteckte Verbindung", "Auf Karte zeigen"))))));
    if ((b.gaps || []).length) parts.push(sec("Lücken", el("ul", { class: "brief-gaps" }, b.gaps.map((g) => el("li", Object.assign({ class: "in" }, delay()),
      el("span", { class: "gap-ico", "aria-hidden": "true", text: "!" }), el("span", { text: g })))), "gaps"));
    if ((b.next_questions || []).length) parts.push(sec("Nächste Fragen", el("div", { class: "brief-chips" }, b.next_questions.map((q) =>
      el("button", Object.assign({ type: "button", class: "brief-chip question in", title: "In das Fragefeld übernehmen", onclick: () => {
        $("aq").value = q; switchTab("fragen"); openDrawer(); $("aq").focus();
      } }, delay()), q)))));
    const foot = ["Jede Aussage verweist auf geprüfte Kanten.", (b.n_usable || 0) + " von " + (b.n_total || 0) + " Kanten belastbar",
      b.model || "", b.created_at ? "erstellt " + fmtDate(b.created_at, true) : "", ((b.cost_usd || 0) * 100).toFixed(1).replace(".", ",") + " Cent"].filter(Boolean);
    parts.push(el("footer", { class: "brief-foot" }, el("p", { class: "small-text muted", text: foot.join(" · ") }),
      b.dropped > 0 ? el("p", { class: "small-text muted", text: plural(b.dropped, "Aussage", "Aussagen") + " ohne Beleg verworfen" }) : null,
      el("button", { type: "button", class: "btn small brief-renew", text: "Neu erstellen", title: "Erstellt das Lagebild neu (ca. 1 Cent)", onclick: () => loadBrief(true) })));
    briefShell(parts);
    $("brief").querySelector(".brief-scroll").scrollTop = 0;
  }
  function briefLoading() {
    briefShell(el("div", { class: "brief-loading", role: "status" }, el("span", { class: "spin", "aria-hidden": "true" }),
      el("p", {}, el("b", { text: "Lagebild wird erstellt …" })), el("p", { class: "small-text muted", text: "ca. 10 Sekunden, ca. 1 Cent" }),
      el("div", { class: "skel" }), el("div", { class: "skel s2" }), el("div", { class: "skel s3" })));
  }
  async function loadBrief(force) {
    if (!S.id || !S.cy) return;
    const id = S.id, req = (S.briefReq = (S.briefReq || 0) + 1);
    if (S.focus && S.brief && S.focus.src === S.brief) clearFocus(true);
    S.brief = null;
    $("connect-bar").hidden = true;
    $("brief-btn").setAttribute("aria-expanded", "true");
    const ok = () => req === S.briefReq && S.id === id;
    try {
      briefLoading();
      if (!force) {
        try {
          const hit = await api("/api/investigations/" + id + "/briefing");
          if (!ok()) return;
          renderBrief(hit); return;
        } catch (e) { if (!ok()) return; if (e.status !== 404) throw e; }
      }
      const b = await post("/api/investigations/" + id + "/briefing", { force: !!force });
      if (!ok()) return;
      renderBrief(b);
    } catch (e) {
      if (!ok()) return;
      closeBrief(true);
      toast("Lagebild fehlgeschlagen: " + friendlyError(e), undefined, { label: "Erneut versuchen", fn: () => loadBrief(force) });
    }
  }

  // ---- Antwort abspielen (Story-Modus) ----
  const playButton = (fn) => el("button", { type: "button", class: "btn small play-btn", onclick: fn,
    title: "Spielt die Verbindung Kante für Kante auf der Karte ab" }, el("span", { "aria-hidden": "true", text: "▶" }), " Abspielen");
  // chains: [[{rid, from, to}]]. accumulate: Kanten bleiben stehen (Verweise ohne Pfad), sonst startet jeder Pfad neu
  function planFromChains(chains, accumulate) {
    const stops = [];
    chains.forEach((c, ci) => {
      const ok = c.filter((s) => relById(s.rid));
      ok.forEach((s, si) => stops.push({ rid: s.rid, from: s.from, to: s.to, chain: ci, first: si === 0, last: si === ok.length - 1 }));
    });
    return { stops, accumulate: !!accumulate, nChains: chains.length };
  }
  function planForAnswer(q) {
    if (!S.data) return { stops: [], accumulate: false, nChains: 0 };
    const paths = (q.paths || []).filter((p) => p.length && p.every((id) => relById(id)));
    if (paths.length) {
      const chains = paths.slice(0, 4).map(chainOf).filter(Boolean).map((c) => c.steps.map((st, i) => ({ rid: st.r.id, from: c.nodes[i], to: c.nodes[i + 1] })));
      return planFromChains(chains, false);
    }
    const seen = new Set(), order = [];
    for (const t of tokensOf(q.answer)) for (const rid of relsForRefs([t])) if (!seen.has(rid)) { seen.add(rid); order.push(rid); }
    return planFromChains(order.slice(0, 12).map((rid) => { const r = relById(rid); return [{ rid, from: r.subject_id, to: r.object_id }]; }), true);
  }
  function bestEvidence(r) {
    const rank = { belegt: 0, belegt_unscharf: 1 };
    return (r.evidences || []).slice().sort((a, b) => (rank[a.gate_status] ?? 2) - (rank[b.gate_status] ?? 2))[0] || null;
  }
  function startStory(plan, title) {
    if (!S.cy || !plan || !plan.stops.length) return;
    stopTimelapse(true);
    stopStory(true);
    clearPreview(); clearFocus(true); resetHighlight(); hoverNode(null);
    reveal(plan.stops.flatMap((s) => [s.from, s.to]));
    let pk = false;
    for (const s of plan.stops) { const r = relById(s.rid); if (r && viewHidden(r)) { S.peek.add(r.id); if (firmEdge(r)) { S.peekN.add(r.subject_id); S.peekN.add(r.object_id); } pk = true; } }
    if (pk) applyFilters();
    S.cy.resize();
    const stops = plan.stops.filter((s) => { const e = S.cy.getElementById("k" + s.rid); return e.nonempty() && !e.hasClass("fhide"); });
    if (!stops.length) { toast("Die Kanten sind durch Filter ausgeblendet. Prüfe die Filter."); return; }
    plan = Object.assign({}, plan, { stops });
    S.story = { plan, title: title || "", i: -1, playing: !reduced(), timer: 0, draw: 0, raf: 0, token: 0, rem: STORY_MS, t0: 0 };
    $("connect-bar").hidden = true; closeFilter(); hideTip();
    if (narrow()) closeDrawers();
    S.cy.batch(() => S.cy.elements().not(".fhide").addClass("sdim"));
    const dots = $("story-dots"); clear(dots);
    stops.forEach((s, k) => dots.append(el("i", { class: "sdot-i" + (k && s.first && !plan.accumulate ? " gap" : "") })));
    $("story").hidden = false;
    $("story").focus({ preventScroll: true });
    syncPause();
    storyGo(0);
  }
  function stopStory(silent) {
    const st = S.story;
    if (!st) { const c = $("story"); if (c) c.hidden = true; return; }
    clearTimeout(st.timer); clearTimeout(st.draw); cancelAnimationFrame(st.raf); st.token++;
    S.story = null;
    $("story").hidden = true;
    if (S.cy && !S.cy.destroyed()) {
      S.cy.batch(() => {
        S.cy.elements(".sdim, .sv, .sc, .sdraw, .sn").removeClass("sdim sv sc sdraw sn");
        S.cy.edges().removeStyle("line-fill line-gradient-stop-colors line-gradient-stop-positions");
        S.cy.nodes().stop(true).removeStyle("width height");
      });
      if (!silent) {
        S.cy.resize();
        const vis = S.cy.elements().not(".fhide");
        if (vis.nonempty()) S.cy.animate({ fit: { eles: vis, padding: 36 }, duration: reduced() ? 0 : 450, easing: "ease-in-out-cubic" });
      }
    }
  }
  function syncPause() {
    const st = S.story, on = !!(st && st.playing);
    $("story-pause-txt").textContent = on ? "Pause" : "Weiter";
    $("story-pause-ico").textContent = on ? "❚❚" : "▶";
    $("story-pause").setAttribute("aria-label", on ? "Pause" : "Weiter");
    $("story").classList.toggle("paused", !on);
  }
  function storyArm(ms) {
    const st = S.story; if (!st) return;
    clearTimeout(st.timer);
    st.rem = ms; st.t0 = performance.now();
    if (st.playing) st.timer = setTimeout(() => storyNext(true), ms);
  }
  function storyToggle() {
    const st = S.story; if (!st) return;
    if (st.playing) { st.playing = false; clearTimeout(st.timer); st.rem = Math.max(400, st.rem - (performance.now() - st.t0)); }
    else { st.playing = true; storyArm(Math.max(400, st.rem)); }
    syncPause();
  }
  function storyNext(auto) {
    const st = S.story; if (!st) return;
    if (st.i >= st.plan.stops.length - 1) { storyFinish(); return; }
    storyGo(st.i + 1);
  }
  function storyPrev() { const st = S.story; if (st) storyGo(Math.max(0, st.i - 1)); }
  function storyFinish() {
    const st = S.story; if (!st) return;
    const stops = st.plan.stops, rels = new Set(stops.map((s) => s.rid));
    const groups = [];
    if (!st.plan.accumulate) for (const s of stops) { (groups[s.chain] = groups[s.chain] || []).push(s.rid); }
    stopStory(true);
    setFocus({ rels, paths: groups.filter(Boolean), title: st.title, chipText: "Abgespielt · " + plural(rels.size, "Kante", "Kanten") });
  }
  function storyCamera(eles, ms) {
    const cy = S.cy, w = cy.width(), h = cy.height(), card = ($("story").offsetHeight || 190) + 30;
    const bb = eles.boundingBox({ includeLabels: false });
    const z = Math.max(cy.minZoom(), Math.min(1.25, Math.max(160, w - 200) / Math.max(bb.w, 1), Math.max(110, h - card - 50) / Math.max(bb.h, 1)));
    const pan = { x: w / 2 - (z * (bb.x1 + bb.x2)) / 2, y: (h - card) / 2 + 14 - (z * (bb.y1 + bb.y2)) / 2 };
    cy.animate({ zoom: z, pan }, { duration: reduced() ? 0 : ms, easing: "ease-in-out-cubic" });
  }
  function popNode(n) {
    if (reduced() || n.empty()) return;
    const w = n.width(), h = n.height();
    n.animate({ style: { width: w * 1.4, height: h * 1.4 } }, { duration: 170, easing: "ease-out-cubic" })
      .animate({ style: { width: w, height: h } }, { duration: 300, easing: "ease-in-out-cubic" });
  }
  function storyGo(i) {
    const st = S.story; if (!st || !S.cy) return;
    const cy = S.cy, stops = st.plan.stops;
    i = Math.max(0, Math.min(stops.length - 1, i));
    clearTimeout(st.timer); clearTimeout(st.draw); cancelAnimationFrame(st.raf);
    const tok = ++st.token, cur = stops[i], first = st.i < 0;
    st.i = i;
    let from0 = 0;
    if (!st.plan.accumulate) { from0 = i; while (from0 > 0 && !stops[from0].first) from0--; }
    const edge = cy.getElementById("k" + cur.rid), fromN = cy.getElementById("e" + cur.from), toN = cy.getElementById("e" + cur.to);
    cy.batch(() => {
      cy.nodes().stop(true).removeStyle("width height");
      cy.elements(".sv, .sc, .sdraw, .sn").removeClass("sv sc sdraw sn");
      cy.edges().removeStyle("line-fill line-gradient-stop-colors line-gradient-stop-positions");
      for (let k = from0; k < i; k++) {
        const s = stops[k];
        cy.getElementById("k" + s.rid).addClass("sv");
        cy.getElementById("e" + s.from).addClass("sv"); cy.getElementById("e" + s.to).addClass("sv");
      }
      fromN.addClass("sv sc"); toN.addClass("sn");
    });
    renderStoryStation(i);
    storyCamera(fromN.union(toN), first ? 750 : 650);
    const r = relById(cur.rid), fwd = !!r && r.subject_id === cur.from;
    const finish = () => {
      if (!S.story || S.story.token !== tok) return;
      edge.removeStyle("line-fill line-gradient-stop-colors line-gradient-stop-positions");
      edge.removeClass("sdraw").addClass("sv");
      fromN.removeClass("sc"); toN.removeClass("sn").addClass("sv sc"); popNode(toN);
    };
    st.draw = setTimeout(() => {
      if (!S.story || S.story.token !== tok) return;
      edge.addClass("sdraw");
      if (reduced()) { finish(); return; }
      const ms = 780, t0 = performance.now();
      const step = (t) => {
        if (!S.story || S.story.token !== tok) return;
        const p = Math.min(1, (t - t0) / ms);
        if (p >= 1) { finish(); return; }
        const pos = Math.min(98, Math.max(2, Math.round((1 - Math.pow(1 - p, 3)) * 100)));
        const cols = fwd ? [ACC, ACC, TRACK, TRACK] : [TRACK, TRACK, ACC, ACC];
        const at = fwd ? [0, pos, pos, 100] : [0, 100 - pos, 100 - pos, 100];
        edge.style({ "line-fill": "linear-gradient", "line-gradient-stop-colors": cols.join(" "), "line-gradient-stop-positions": at.map((x) => x + "%").join(" ") });
        st.raf = requestAnimationFrame(step);
      };
      st.raf = requestAnimationFrame(step);
    }, reduced() ? 0 : first ? 650 : 420);
    storyArm(first ? STORY_MS + 300 : STORY_MS);
  }
  function renderStoryStation(i) {
    const st = S.story, stops = st.plan.stops, s = stops[i], r = relById(s.rid);
    const multi = st.plan.nChains > 1 && !st.plan.accumulate;
    $("story-pos").textContent = "Station " + (i + 1) + " von " + stops.length;
    $("story-ttl").textContent = (multi ? "Pfad " + (s.chain + 1) + " von " + st.plan.nChains + " · " : "") + cut(st.title, 60);
    const body = $("story-body"); clear(body);
    if (r) {
      const ev = bestEvidence(r), names = [r.subject_name, r.object_name];
      for (const id of [r.subject_id, r.object_id]) { const en = entityById(id); if (en) names.push(...(en.aliases || [])); }
      const q = ev ? el("blockquote", { class: "story-quote" }) : null;
      if (q) { q.append("„"); markNames(cut(ev.quote || "", 160), names, q); q.append("“"); }
      const bad = verdictOf(r) && verdictOf(r) !== "traegt" && r.verify_note;
      body.append(
        el("div", { class: "story-sent" }, el("strong", { text: r.subject_name }), " ", el("span", { class: "verb", text: verbOf(r.predicate) }), " ", el("strong", { text: r.object_name })),
        el("div", { class: "story-plq" }, el("span", { class: "badge " + r.status, text: statusPlain(r) }), g2Badge(r),
          el("span", { class: "chip strength " + strengthOf(r).cls, text: strengthOf(r).text })),
        q || el("p", { class: "muted small-text", text: "Kein Zitat gespeichert." }),
        el("div", { class: "story-dom" }, ev ? el("span", { class: "story-dom-n", text: domainOf(ev.source_url) || "Quelle" }) : null,
          bad ? el("span", { class: "story-g2", text: cut(r.verify_note, 120) }) : null));
      announce("Station " + (i + 1) + ": " + sentenceText(r));
    }
    body.classList.remove("enter"); void body.offsetWidth; body.classList.add("enter");
    [...$("story-dots").children].forEach((d, k) => {
      d.classList.toggle("done", k < i); d.classList.remove("on");
    });
    const cur = $("story-dots").children[i];
    if (cur) { void cur.offsetWidth; cur.classList.add("on"); }
  }

  // ---- Überraschende Verbindungen ----
  function ensureSurprises() {
    const id = S.id;
    if (S.surpCache.has(id) || S.surpBusy === id) return;
    S.surpBusy = id;
    computeSurprises(id).then((list) => {
      if (S.surpBusy === id) S.surpBusy = null;
      if (list) S.surpCache.set(id, list);
      fillSurprise();
    }).catch(() => { if (S.surpBusy === id) S.surpBusy = null; });
  }
  async function computeSurprises(id) {
    const { entities, relations } = S.data;
    const pk = (a, b) => (a < b ? a + "-" + b : b + "-" + a);
    const direct = new Set(relations.map((r) => pk(r.subject_id, r.object_id)));
    const score = (e) => (S.inq.has(e.id) ? 100 : 0) + (S.deg.get(e.id) || 0) + (e.type === "unternehmen" ? 3 : 2);
    const cand = entities.filter((e) => (e.type === "unternehmen" || e.type === "marke") && (S.deg.get(e.id) || 0) >= 2)
      .sort((a, b) => score(b) - score(a)).slice(0, 9);
    const pairs = [];
    for (let i = 0; i < cand.length; i++) for (let j = i + 1; j < cand.length; j++) {
      const a = cand[i], b = cand[j];
      if (direct.has(pk(a.id, b.id)) || S.compOf.get(a.id) !== S.compOf.get(b.id)) continue;
      pairs.push({ a, b, s: score(a) + score(b) });
    }
    pairs.sort((x, y) => y.s - x.s);
    const found = [];
    for (const p of pairs.slice(0, 40)) {
      if (S.id !== id) return null;
      let res;
      try { res = await api("/api/investigations/" + id + "/path?a=" + p.a.id + "&b=" + p.b.id); } catch (_) { await sleep(60); continue; }
      let best = null;
      for (const path of res.paths || []) {
        if (path.length < 2 || path.length > 3) continue;
        if (path.some((st) => { const rr = relById(st.relation_id); return !rr || (S.view === "reliable" && questionable(rr)); })) continue;
        const vs = path.map((st) => verdictOf(relById(st.relation_id)));
        const bad = vs.filter((v) => v === "traegt_nicht").length, part = vs.filter((v) => v === "teilweise").length;
        const q = bad * 10 + part * 3 + (path.length - 2);
        if (!best || q < best.q) best = { path, q, bad, part };
      }
      if (best) {
        const mids = best.path.slice(0, -1).map((st) => st.to_id);
        found.push({ a: p.a.id, b: p.b.id, mids, steps: best.path.map((st) => ({ rid: st.relation_id, from: st.from_id, to: st.to_id })),
          bad: best.bad, part: best.part, rank: p.s - best.q * 8 });
      }
      if (found.length >= 8) break;
      await sleep(40);
    }
    found.sort((x, y) => y.rank - x.rank);
    const out = [], used = new Set();
    for (const f of found) {
      const k = f.mids.slice().sort().join(",");
      if (used.has(k)) continue;
      used.add(k); out.push(f);
      if (out.length >= 3) break;
    }
    return out;
  }
  function fillSurprise() {
    const box = $("surprise"); if (!box) return;
    clear(box);
    const list = S.surpCache.get(S.id);
    if (!list) { box.append(el("div", { class: "surp-load small-text muted", text: "Suche überraschende Verbindungen …" })); return; }
    if (!list.length) return;
    box.append(el("div", { class: "sec-title sec-first", text: "Überraschende Verbindungen" }),
      el("p", { class: "muted small-text", style: "margin-bottom:8px", text: "Firmen ohne direkten Beleg, die über Zwischenstationen zusammenhängen." }));
    for (const f of list) {
      const A = entName(f.a), B = entName(f.b), mids = f.mids.map(entName);
      const via = mids.length > 1 ? mids.slice(0, -1).join(", ") + " und " + mids[mids.length - 1] : mids[0];
      const rels = new Set(f.steps.map((s) => s.rid));
      box.append(el("div", { class: "surp-card" },
        el("div", { class: "surp-pair" }, A, el("span", { class: "arrow", text: "↔" }), B),
        el("div", { class: "surp-via", text: "kein direkter Beleg, aber verbunden über " + via }),
        f.bad ? el("div", { class: "surp-hint bad", text: "Ein Glied trägt inhaltlich nicht (KI-Prüfung)" })
          : f.part ? el("div", { class: "surp-hint mid", text: "Ein Glied nur teilweise belegt (KI-Prüfung)" }) : null,
        el("div", { class: "surp-act" }, playButton(() => startStory(planFromChains([f.steps], false), A + " und " + B)),
          el("button", { type: "button", class: "btn small", text: "Auf Karte zeigen", onclick: () => {
            stopStory(true);
            if (!setFocus({ rels, paths: [f.steps.map((s) => s.rid)], title: "Verbindung " + A + " bis " + B, chipText: "Verbindung " + A + " bis " + B })) toast("Die Kanten sind durch Filter ausgeblendet.");
          } }))));
    }
  }

  // ---- Verbindung finden ----
  const entName =(id) => { const e = entityById(id); return e ? e.name : "?"; };
  function entHits(q) {
    q = q.trim().toLowerCase();
    if (!q || !S.data) return [];
    const starts = (e) => (e.name.toLowerCase().startsWith(q) ? 0 : 1);
    return S.data.entities.filter((e) => e.name.toLowerCase().includes(q) || (e.aliases || []).some((a) => String(a).toLowerCase().includes(q)))
      .sort((a, b) => starts(a) - starts(b) || (S.deg.get(b.id) || 0) - (S.deg.get(a.id) || 0)).slice(0, 7);
  }
  function updateGo() {
    $("connect-go").disabled = !($("c-from")._eid && $("c-to")._eid);
  }
  function setPick(inputId, ent) {
    const inp = $(inputId);
    inp.value = ent ? ent.name : ""; inp._eid = ent ? ent.id : null;
    $(inputId + "-res").hidden = true;
    updateGo();
  }
  function wirePicker(inputId) {
    const inp = $(inputId), ul = $(inputId + "-res");
    const render = () => {
      clear(ul);
      const hits = entHits(inp.value);
      ul.hidden = !hits.length && !inp.value.trim();
      hits.forEach((e, i) => ul.append(el("li", { class: i === 0 ? "on" : "", onmousedown: (ev) => { ev.preventDefault(); pick(e); } },
        e.name, el("span", { text: (TYPE_STYLE[e.type] || { label: e.type }).label }))));
      if (!hits.length && inp.value.trim()) ul.append(el("li", { text: "Keine Treffer" }));
    };
    const pick = (e) => { setPick(inputId, e); if ($("c-from")._eid && $("c-to")._eid) runConnect(); else if (inputId === "c-from") $("c-to").focus(); };
    inp.addEventListener("input", () => { inp._eid = null; updateGo(); $("connect-msg").textContent = ""; render(); });
    inp.addEventListener("focus", render);
    inp.addEventListener("blur", () => { ul.hidden = true; });
    inp.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") { ev.preventDefault(); const h = entHits(inp.value); if (h.length && !inp._eid) pick(h[0]); else runConnect(); }
      if (ev.key === "Escape" && !ul.hidden) { ul.hidden = true; ev.stopPropagation(); }
    });
  }
  function openConnect(fromId) {
    if (!S.data) return;
    closeFilter();
    $("connect-bar").hidden = false;
    setPick("c-from", fromId ? entityById(fromId) : null);
    setPick("c-to", null);
    $("connect-msg").textContent = "";
    (fromId ? $("c-to") : $("c-from")).focus();
  }
  async function runConnect() {
    const a = $("c-from")._eid, b = $("c-to")._eid, invId = S.id;
    if (!a || !b) return;
    const msg = $("connect-msg");
    if (a === b) { msg.textContent = "Bitte zwei verschiedene Firmen wählen."; return; }
    msg.textContent = "Suche …";
    try {
      const r = await api("/api/investigations/" + invId + "/path?a=" + a + "&b=" + b);
      if (S.id !== invId) return;
      const paths = r.paths || [];
      renderPathPanel(a, b, paths);
      const title = "Verbindung " + entName(a) + " bis " + entName(b);
      if (paths.length) {
        const rels = new Set(); paths.forEach((p) => p.forEach((st) => rels.add(st.relation_id)));
        setFocus({ rels, paths: paths.map((p) => p.map((st) => st.relation_id)), title, src: "path" });
        msg.textContent = plural(paths.length, "Pfad", "Pfade") + " gefunden";
        msg.classList.remove("connect-msg-bad");
      } else {
        setFocus({ rels: new Set(), nodes: new Set([a, b]), paths: [], src: "path", noZoom: true, chipText: "Keine Verbindung zwischen " + entName(a) + " und " + entName(b) });
        msg.textContent = "Keine Verbindung gefunden";
        msg.classList.add("connect-msg-bad");
      }
    } catch (e) { msg.textContent = friendlyError(e); msg.classList.add("connect-msg-bad"); }
  }
  function renderPathPanel(a, b, paths) {
    S.beleg = "detail";
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const A = entName(a), B = entName(b);
    box.append(backBtn(), el("h2", { class: "triple" }, A, el("span", { class: "arrow", text: "↔" }), B));
    if (paths.length) {
      const plan = planFromChains(paths.map((p) => p.map((st) => ({ rid: st.relation_id, from: st.from_id, to: st.to_id }))), false);
      box.append(el("div", { class: "play-row" }, playButton(() => startStory(planFromChains(paths.map((p) => p.map((st) => ({ rid: st.relation_id, from: st.from_id, to: st.to_id }))), false), A + " bis " + B)),
        el("span", { class: "small-text muted", text: plural(plan.stops.length, "Station", "Stationen") })));
    }
    if (!paths.length) {
      box.append(el("div", { class: "path-nohit", text: "In dieser Karte gibt es keine Verbindung zwischen " + A + " und " + B
        + ". Mit „Zur Karte hinzufügen“ kannst du gezielt weiter recherchieren." }),
        el("button", { type: "button", class: "btn primary", text: "Zur Karte hinzufügen", disabled: !canExtend(),
          onclick: () => { closeDrawers(); openModal("Welche Verbindungen gibt es zwischen " + A + " und " + B + "?", { extend: true }); } }));
      return;
    }
    paths.forEach((p, i) => {
      box.append(el("div", { class: "sec-title", text: (paths.length > 1 ? "Pfad " + (i + 1) + " · " : "") + plural(p.length, "Kante", "Kanten") }));
      p.forEach((st, j) => {
        const r = relById(st.relation_id);
        if (!r) return;
        const ev = r.evidences[0];
        const arrow = st.direction === "rueckwaerts" ? "←" : "→";
        const open = () => centerEdge(r.id);
        box.append(el("div", { class: "path-st", tabindex: "0", role: "button", onclick: open,
          onkeydown: (ev2) => { if (ev2.key === "Enter" || ev2.key === " ") { ev2.preventDefault(); open(); } } },
          el("div", { class: "triple" }, el("span", { class: "no", text: String(j + 1) }), entName(st.from_id), el("span", { class: "arrow", text: arrow }),
            el("span", { class: "chip pred", text: predLabel(st.predicate) }), el("span", { class: "arrow", text: arrow }), entName(st.to_id)),
          ev ? el("blockquote", { class: "ev-quote", text: "„" + cut(ev.quote, 150) + "“" }) : null,
          ev ? el("div", { class: "src" }, el("b", { text: domainOf(ev.source_url) || "Quelle" }), " ", cut(ev.source_title || "", 70)) : null,
          el("div", { class: "foot" }, el("span", { class: "foot-badges" }, badge(r.status), g2Badge(r, true)),
            el("button", { type: "button", class: "btn ghost small", text: "Beleg öffnen", onclick: (ev2) => { ev2.stopPropagation(); selectEdge(r.id, true); } }))));
        if (j < p.length - 1) box.append(el("div", { class: "path-conn", "aria-hidden": "true", text: "▼" }));
      });
    });
  }

  // ---- Zoom und Suche ----
  function zoomBy(f) {
    if (!S.cy) return;
    const w = S.cy.width(), h = S.cy.height();
    S.cy.animate({ zoom: { level: Math.max(S.cy.minZoom(), Math.min(S.cy.maxZoom(), S.cy.zoom() * f)), renderedPosition: { x: w / 2, y: h / 2 } }, duration: reduced() ? 0 : 150 });
  }
  function searchHits(q) {
    q = q.trim().toLowerCase();
    if (!q || !S.cy) return [];
    return S.data.entities.filter((e) => {
      const n = S.cy.getElementById("e" + e.id);
      if (n.empty() || S.hidden.type.has(e.type) || (firmHiddenType(e.type) && !S.peekN.has(e.id)) || (S.hideIso && !(S.deg.get(e.id) || 0))) return false;
      return e.name.toLowerCase().includes(q) || (e.aliases || []).some((a) => String(a).toLowerCase().includes(q));
    }).slice(0, 7);
  }
  function focusEntity(id) {
    if (S.cy) reveal([Number(id)]);
    const n = S.cy && S.cy.getElementById("e" + id);
    if (!n || n.empty()) return;
    highlightNode(n); showNode(id);
    S.cy.animate({ center: { eles: n }, zoom: Math.max(S.cy.zoom(), 1.1), duration: reduced() ? 0 : 250 });
  }
  function renderSearch() {
    const ul = $("search-res"); clear(ul);
    const hits = searchHits($("search").value);
    ul.hidden = !hits.length;
    hits.forEach((e, i) => ul.append(el("li", { class: i === 0 ? "on" : "", onmousedown: (ev) => { ev.preventDefault(); pickSearch(e.id); } },
      e.name, el("span", { text: (TYPE_STYLE[e.type] || { label: e.type }).label }))));
    if (!hits.length && $("search").value.trim()) { ul.hidden = false; ul.append(el("li", { text: "Keine Treffer" })); }
  }
  function pickSearch(id) {
    $("search").value = ""; $("search-res").hidden = true; $("search").blur();
    focusEntity(id);
  }

  // ---- Belegpanel ----
  function switchTab(name) {
    for (const t of document.querySelectorAll(".tab")) {
      const on = t.dataset.tab === name;
      t.classList.toggle("active", on); t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1;
    }
    $("tab-beleg").hidden = name !== "beleg";
    $("tab-fragen").hidden = name !== "fragen";
    $("tab-quellen").hidden = name !== "quellen";
  }
  function entityById(id) { return S.data.entities.find((e) => e.id === Number(id)); }
  function relById(id) { return S.data.relations.find((r) => r.id === Number(id)); }

  // Zitat mit hervorgehobenen Firmennamen, sicher per Textknoten aufgeteilt
  function markNames(text, names, parent) {
    const list = [...new Set(names.map((n) => String(n || "").trim()).filter((n) => n.length >= 2))].sort((a, b) => b.length - a.length);
    if (!list.length) { parent.append(document.createTextNode(text)); return parent; }
    const re = new RegExp("(" + list.map((n) => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi");
    text.split(re).forEach((part, i) => {
      if (!part) return;
      parent.append(i % 2 ? el("mark", { class: "nm-hl", text: part }) : document.createTextNode(part));
    });
    return parent;
  }
  function evidenceCard(ev, names, opts) {
    const okUrl = ev.source_url && /^https?:\/\//i.test(ev.source_url);
    const dom = domainOf(ev.source_url) || "Quelle";
    const q = el("blockquote", { class: "quote" });
    q.append("„"); markNames(ev.quote || "", names, q); q.append("“");
    return el("div", { class: "ev-card" + (opts && opts.best ? " best" : "") },
      q,
      el("div", { class: "src-card" },
        avatar(dom),
        el("div", { class: "src-card-txt" },
          el("div", { class: "src-card-dom", text: dom }),
          el("div", { class: "src-card-title", text: cut(ev.source_title || "(ohne Titel)", 90) }),
          el("div", { class: "src-card-meta" }, ev.source_fetched_at ? "Abgerufen " + fmtDate(ev.source_fetched_at, false) + " · " : "",
            el("button", { type: "button", class: "link-btn", title: "Ganzen Textabschnitt lesen", text: "Abschnitt A" + ev.chunk_id, onclick: () => showChunk(ev.chunk_id) }))),
        okUrl ? el("a", { class: "src-open", href: quoteLink(ev.source_url, ev.quote), title: QUOTE_TIP, target: "_blank", rel: "noopener noreferrer", text: "Quelle öffnen ↗" }) : null));
  }
  function infoTip(text, g2) {
    const tip = el("span", { class: g2 ? "g2-tip" : "info-tip", role: "tooltip", text });
    const b = el("button", { type: "button", class: g2 ? "g2-i" : "info-i", "aria-label": g2 ? "Was ist die KI-Prüfung?" : "Was heißt das?", title: g2 ? "Was ist die KI-Prüfung?" : "Was heißt das?" }, "i");
    return el("span", { class: "info-wrap" + (g2 ? " g2-wrap" : "") }, b, tip);
  }
  // Gate 2 im Belegpanel: Plakette, Grund in Klartext, Satz der KI, Kennzeichnung
  function g2Block(r) {
    const v = verdictOf(r);
    if (!v) return null;
    const issue = r.verify_issue && G2_ISSUE[r.verify_issue] && r.verify_issue !== "keins" ? G2_ISSUE[r.verify_issue] : "";
    return el("div", { class: "g2-block " + G2[v].cls },
      el("div", { class: "g2-head" }, g2Badge(r), issue && v !== "traegt" ? el("span", { class: "g2-issue", text: "Grund: " + issue }) : null),
      r.verify_note ? el("p", { class: "g2-note", text: r.verify_note }) : null,
      el("div", { class: "g2-foot" }, el("span", { text: "KI-Prüfung (nano), bitte selbst kontrollieren" }), infoTip(G2_INFO, true)));
  }

  function selectEdge(relId, fromRef) {
    const r = relById(relId);
    if (!r) { toast("Kante K" + relId + " ist in dieser Untersuchung nicht vorhanden."); return; }
    S.beleg = "detail";
    if (S.cy) {
      reveal([r.subject_id, r.object_id]);
      if (viewHidden(r)) { S.peek.add(r.id); S.peekN.add(r.subject_id); S.peekN.add(r.object_id); applyFilters(); }
      const e = S.cy.getElementById("k" + relId);
      if (e.nonempty()) { highlightEdge(e); if (fromRef) S.cy.animate({ center: { eles: e }, duration: 200 }); }
    }
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const names = [r.subject_name, r.object_name];
    for (const id of [r.subject_id, r.object_id]) { const en = entityById(id); if (en) names.push(...(en.aliases || [])); }
    const rank = { belegt: 0, belegt_unscharf: 1 };
    const evs = (r.evidences || []).slice().sort((a, b) => (rank[a.gate_status] ?? 2) - (rank[b.gate_status] ?? 2));
    const time = TIME_LABEL[r.zeitbezug] || "Zeitpunkt offen";
    const panel = el("div", { class: "edge-panel" });
    panel.append(
      backBtn(),
      el("h2", { class: "sentence" }, sentenceEl(r)),
      el("div", { class: "plaques" },
        el("span", { class: "badge " + r.status, text: statusPlain(r) }),
        g2Badge(r),
        el("span", { class: "chip strength " + strengthOf(r).cls, text: strengthOf(r).text, title: "Zahl unabhängiger Quellen-Domains hinter dieser Kante" }),
        el("span", { class: "chip time" + (r.zeitbezug === "historisch" ? " hist" : ""), text: time }),
        r.user_decision ? el("span", { class: "chip decided " + r.user_decision, text: r.user_decision === "verworfen" ? "von dir verworfen" : "von dir bestätigt" }) : null,
        infoTip("Wörtlich belegt heißt: Das Zitat steht Wort für Wort in der Quelle. Sinngemäß belegt heißt: Es wurde nur ähnlich gefunden. Ob das Zitat die Beziehung wirklich trägt, prüfst du selbst.")));
    if (questionable(r)) {
      const why = r.status === "unbelegt" ? "Das Zitat wurde in der Quelle nicht gefunden." : "Die KI-Prüfung sagt, das Zitat trägt die Beziehung nicht.";
      panel.append(el("div", { class: "warn-box weak", role: "note" }, el("span", { class: "weak-ico", "aria-hidden": "true", text: "!" }),
        el("div", {}, el("b", { text: "Fraglich. " }), why,
          S.view === "reliable" ? el("span", {}, " In der Ansicht „Verlässlich“ ist diese Kante ausgeblendet und nur gerade sichtbar. ",
            el("button", { type: "button", class: "link-btn", text: "Alle Kanten zeigen", onclick: () => setView("all") })) : null)));
    }
    const gb = g2Block(r);
    if (gb) panel.append(gb);
    for (const c of conflictsOf(r.id)) {
      panel.append(el("div", { class: "warn-box" }, "Möglicher Widerspruch mit ",
        el("button", { type: "button", class: "ref", title: "Kante öffnen", text: "Kante " + c.other, "data-ref": "K" + c.other,
          onclick: () => selectEdge(c.other, true) }), ": " + c.grund));
    }
    if (!evs.length) panel.append(el("p", { class: "muted", style: "margin:14px 0", text: "Keine Evidenz gespeichert." }));
    else {
      panel.append(el("div", { class: "sec-title", text: "Beleg" }), evidenceCard(evs[0], names, { best: true }));
      if (evs.length > 1) {
        const more = el("details", { class: "more-ev" }, el("summary", { text: plural(evs.length - 1, "weiterer Beleg", "weitere Belege") }));
        for (const ev of evs.slice(1)) more.append(evidenceCard(ev, names));
        panel.append(more);
      }
    }
    panel.append(
      el("div", { class: "dec-bar" },
        el("span", { class: "dec-label", text: "Deine Prüfung" }),
        el("div", { class: "dec-row", role: "group", "aria-label": "Prüfung" },
          el("button", { type: "button", class: "btn small" + (r.user_decision === "bestaetigt" ? " dec-on" : ""), text: "Bestätigen", onclick: () => decide(r.id, "bestaetigt") }),
          el("button", { type: "button", class: "btn small" + (r.user_decision === "verworfen" ? " dec-on" : ""), text: "Verwerfen", onclick: () => decide(r.id, "verworfen") }),
          el("button", { type: "button", class: "btn small", text: "Zurücksetzen", disabled: !r.user_decision, onclick: () => decide(r.id, null) }))),
      el("dl", { class: "kv mini" },
        el("dt", { text: "Kante" }), el("dd", { text: "K" + r.id }),
        el("dt", { text: "Prüfung" }), el("dd", {}, r.user_decision === "verworfen"
          ? el("span", { class: "tag-rej", text: "verworfen" }) : (DECISION_LABEL[r.user_decision] || "offen"))));
    box.append(panel);
  }

  async function decide(relId, decision) {
    try {
      await post("/api/relations/" + relId + "/decision", { decision });
      const data = await api("/api/investigations/" + S.id);
      S.data.relations = data.relations; S.data.conflicts = data.conflicts;
      if (data.entities) { S.data.entities = data.entities; S.entRel = new Map(data.entities.map((e) => [e.id, isNum(e.relevance) ? e.relevance : null])); }
      if (data.investigation) S.data.investigation = data.investigation;
      prepareDerived();
      renderHead(); refreshEdgeState(); selectEdge(relId, false);
    } catch (e) { toast("Entscheidung fehlgeschlagen: " + friendlyError(e)); }
  }

  function showNode(entId) {
    const e = entityById(entId);
    if (!e) return;
    S.beleg = "detail";
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const ts = TYPE_STYLE[e.type];
    const rels = S.data.relations.filter((r) => r.subject_id === e.id || r.object_id === e.id);
    const aliases = e.aliases || [];
    const sum0 = summaryOf(e);
    // Nur Firmen: Nachbarn vom Typ Produkt, Technologie, sonstige Person stehen nicht in der Karte, sie kommen in eine eigene Zeile
    const hiddenNb = [];
    const sum = {};
    for (const k of Object.keys(sum0)) {
      if (!Array.isArray(sum0[k])) { sum[k] = sum0[k]; continue; }
      sum[k] = sum0[k].filter((x) => { if (!firmHiddenId(x.id)) return true; if (!hiddenNb.some((h) => h.id === x.id)) hiddenNb.push(x); return false; });
    }
    const keys = [...GROUP_ORDER, ...Object.keys(sum).filter((k) => !GROUP_ORDER.includes(k))].filter((k) => Array.isArray(sum[k]) && sum[k].length);
    const panel = el("div", { class: "node-panel" });
    panel.append(
      backBtn(),
      el("h2", { class: "node-name", text: e.name }),
      el("div", { class: "node-meta" },
        el("span", { class: "chip type-chip", style: ts ? "background:color-mix(in srgb," + ts.color + " 18%,transparent);color:color-mix(in srgb," + ts.color + " 72%,var(--text))" : "", text: ts ? ts.label : e.type }),
        el("span", { class: "node-count", text: plural(S.deg.get(e.id) || rels.length, "Verbindung", "Verbindungen") }),
        S.inq.has(e.id) ? el("span", { class: "chip inq-chip", text: "in der Frage genannt" }) : null));
    const sumBox = el("div", { class: "sum" });
    for (const k of keys) {
      const items = sum[k].slice().sort((a, b) => (a.status === "belegt" ? 0 : 1) - (b.status === "belegt" ? 0 : 1));
      const vbox = el("div", { class: "sum-v" });
      const chip = (x) => el("button", { type: "button", class: "ent-chip", title: (STATUS[x.status] || { label: x.status }).label + ". Firma öffnen", onclick: () => focusEntity(x.id) },
        el("i", { class: "st-dot " + x.status, "aria-hidden": "true" }), x.name);
      items.slice(0, 8).forEach((x) => vbox.append(chip(x)));
      if (items.length > 8) {
        const rest = items.slice(8);
        const more = el("button", { type: "button", class: "ent-chip more", text: "+" + rest.length + " weitere", onclick: () => { more.remove(); rest.forEach((x) => vbox.append(chip(x))); } });
        vbox.append(more);
      }
      sumBox.append(el("div", { class: "sum-row" }, el("div", { class: "sum-k", text: GROUP_LABEL[k] || (k[0].toUpperCase() + k.slice(1).replace(/_/g, " ")) }), vbox));
    }
    if (hiddenNb.length) {
      const names = hiddenNb.slice(0, 8).map((x) => x.name).join(", ");
      sumBox.append(el("div", { class: "sum-row" },
        el("div", { class: "sum-v firm-hid", text: "Produkte und Technologien: " + names + (hiddenNb.length > 8 ? " und " + (hiddenNb.length - 8) + " weitere" : "") })));
    }
    if (!keys.length && !hiddenNb.length) sumBox.append(el("p", { class: "muted", text: "Keine Verbindungen." }));
    panel.append(sumBox,
      el("div", { class: "node-actions" },
        el("button", { type: "button", class: "btn small", text: "Verbindung zu …", title: "Zeigt, wie " + e.name + " mit einer anderen Firma zusammenhängt",
          onclick: () => { closeDrawers(); openConnect(e.id); } }),
        el("button", { type: "button", class: "btn small", text: "Zur Karte hinzufügen",
          title: "Öffnet „Zur Karte hinzufügen“ mit vorbereiteter Frage, startet nichts", onclick: () => followUp(e) })));
    if (aliases.length) {
      panel.append(el("details", { class: "fold" }, el("summary", { text: "Aliase (" + aliases.length + ")" }),
        el("div", { class: "chips", style: "margin-top:6px" }, aliases.map((a) => el("span", { class: "chip", text: String(a) })))));
    }
    if (rels.length) {
      const d = el("details", { class: "fold" }, el("summary", { text: "Alle " + rels.length + " Kanten mit Belegen" }));
      for (const r of rels) {
        d.append(el("button", { type: "button", class: "edge-link", onclick: () => selectEdge(r.id, true) },
          sentenceText(r), el("span", { class: "st", text: statusPlain(r) })));
      }
      panel.append(d);
    }
    box.append(panel);
  }

  function followUp(e) {
    closeDrawers();
    openModal("Welche Beziehungen hat " + e.name + " zu Unternehmen, Marken, Produkten oder Technologien?", { extend: true });
  }

  async function getChunk(id) {
    if (S.chunks.has(id)) return S.chunks.get(id);
    const c = await api("/api/chunks/" + id);
    S.chunks.set(id, c);
    return c;
  }
  async function showChunk(chunkId) {
    S.beleg = "detail";
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    box.append(el("h2", { text: "Abschnitt A" + chunkId }), el("p", { class: "muted", text: "Lädt…" }));
    try {
      const c = await getChunk(chunkId);
      clear(box);
      box.append(el("h2", { text: "Abschnitt A" + c.id }),
        el("div", { class: "src", style: "margin-top:8px" }, el("b", { text: domainOf(c.source_url) || "Quelle" }), " ", el("span", { class: "muted", text: c.source_title || "(ohne Titel)" })),
        c.source_url && /^https?:\/\//i.test(c.source_url)
          ? el("div", { class: "link-line" }, el("a", { href: quoteLink(c.source_url, firstWords((c.text || "").split(/\n+/).map((x) => x.trim()).find(Boolean) || "", 8)), title: QUOTE_TIP, target: "_blank", rel: "noopener noreferrer", text: "Quelle öffnen ↗" })) : null,
        el("blockquote", { class: "chunk-text", text: c.text }));
    } catch (e) { clear(box); box.append(el("p", { class: "err", text: "Abschnitt nicht ladbar: " + friendlyError(e) })); }
  }

  // ---- Fragen ----
  function refChip(id) {
    const num = parseInt(id.slice(1), 10), isK = id.startsWith("K");
    const b = el("button", { type: "button", class: "ref", "data-ref": id, text: (isK ? "Kante " : "Abschnitt ") + num,
      title: isK ? "Kante öffnen" : "Abschnitt öffnen", onclick: () => (isK ? selectEdge(num, true) : showChunk(num)) });
    if (isK) {
      const r = relById(num);
      if (r && verdictOf(r)) { b.classList.add("g2dot", G2[verdictOf(r)].cls); b.setAttribute("data-g2", r.verify_verdict); }
      if (r) {
        const q = r.evidences && r.evidences[0] ? ": „" + cut(r.evidences[0].quote, 110) + "“" : "";
        b.title = r.subject_name + " → " + predLabel(r.predicate) + " → " + r.object_name + q + (verdictOf(r) ? "\nKI-Prüfung: " + G2[verdictOf(r)].label : "");
      }
    } else {
      const load = () => {
        if (b.dataset.t) return;
        b.dataset.t = "1";
        getChunk(num).then((c) => { b.title = "„" + cut(c.text, 160) + "“"; }).catch(() => { delete b.dataset.t; });
      };
      b.addEventListener("mouseenter", load); b.addEventListener("focus", load);
    }
    return b;
  }
  function renderInline(text, parent) {
    const parts = text.split(/(\*\*[^*]+\*\*|\[[KA]\d+(?:\s*[,;]\s*[KA]\d+)*\])/);
    for (const p of parts) {
      if (!p) continue;
      if (p.startsWith("**") && p.endsWith("**") && p.length > 4) parent.append(el("strong", { text: p.slice(2, -2) }));
      else if (/^\[[KA]\d+/.test(p)) {
        p.slice(1, -1).split(/[,;]/).map((x) => x.trim()).forEach((id, i) => { if (i) parent.append(" "); parent.append(refChip(id)); });
      } else parent.append(document.createTextNode(p));
    }
  }
  const HEAD_RE = /^\s*(?:\d+[.)]\s+)?\*\*(Kurzantwort|Belege|Nicht belegt):?\*\*:?\s*(.*)$/i;
  const GAP_RE = /nicht belegt|keine direkte beziehung gefunden/i;
  const hasGap = (text) => GAP_RE.test(String(text || ""));
  function hoverRefs(node, text) {
    const toks = tokensOf(text);
    if (!toks.length) return;
    node.classList.add("has-refs");
    node.addEventListener("mouseenter", () => previewRefs(toks));
    node.addEventListener("mouseleave", clearPreview);
  }
  // Pfadkette: Stationen in Laufrichtung, Pfeil zeigt die Richtung der Kante
  function chainOf(rids) {
    const rels = rids.map(relById);
    if (!rels.length || rels.some((r) => !r)) return null;
    let cur = rels[0].subject_id;
    if (rels.length > 1) {
      const sh = [rels[1].subject_id, rels[1].object_id];
      const st = [rels[0].subject_id, rels[0].object_id].find((n) => !sh.includes(n));
      if (st !== undefined) cur = st;
    }
    const nodes = [cur], steps = [];
    for (const r of rels) {
      const fwd = r.subject_id === cur;
      cur = fwd ? r.object_id : r.subject_id;
      steps.push({ r, fwd }); nodes.push(cur);
    }
    return { nodes, steps };
  }
  function pathChains(paths) {
    const list = (paths || []).slice(0, 3).map(chainOf).filter(Boolean);
    if (!list.length) return null;
    const box = el("div", { class: "pchains" });
    list.forEach((c, i) => {
      const row = el("div", { class: "pchain" }, el("div", { class: "pchain-label", text: list.length > 1 ? "Pfad " + (i + 1) : "Verbindung" }));
      c.nodes.forEach((id, j) => {
        row.append(el("button", { type: "button", class: "pnode", text: entName(id), title: "Knoten zentrieren", onclick: () => centerNode(id) }));
        if (j < c.steps.length) {
          const st = c.steps[j];
          row.append(el("button", { type: "button", class: "parrow", title: st.r.subject_name + " → " + predLabel(st.r.predicate) + " → " + st.r.object_name,
            onclick: () => centerEdge(st.r.id) }, el("b", { text: st.fwd ? "→" : "←" }), el("small", { text: predLabel(st.r.predicate) })));
        }
      });
      box.append(row);
    });
    return box;
  }
  // Quelle (Domain) zu einem Verweis: Kanten sofort, Abschnitte über den Chunk
  function srcMini(token, host) {
    const num = parseInt(token.slice(1), 10);
    const put = (url) => { const d = domainOf(url); if (d && ![...host.children].some((c) => c.textContent === d)) host.append(el("span", { class: "src-mini", text: d })); };
    if (token[0] === "K") { const r = relById(num); if (r && r.evidences && r.evidences[0]) put(r.evidences[0].source_url); }
    else getChunk(num).then((c) => put(c.source_url)).catch(() => { /* Quelle bleibt leer */ });
  }
  const REF_RE = /\s*\[[KA]\d+(?:\s*[,;]\s*[KA]\d+)*\]/g;
  // Rohbegriffe wie "—besitzt_beteiligung→" sind nie für Menschen gedacht: in lesbare Wörter umsetzen
  function cleanRaw(text) {
    const nice = (k) => RAW_PRED[k.toLowerCase()] || k.replace(/_/g, " ");
    let t = String(text || "");
    t = t.replace(/(?:\s+-{1,2}|\s*[—–]{1,2})\s*([a-zäöüß]+(?:_[a-zäöüß]+)*)\s*(?:→|[-—–]{1,2}>)\s*/gi, (m, k) => " " + nice(k) + " ");
    t = t.replace(/\b(besitzt_beteiligung|liefert_an|gehoert_zu|kooperiert_mit|nutzt_technologie|konkurriert_mit)\b/gi, (m, k) => nice(k));
    return t;
  }
  const VERD_RANK = { traegt: 1, teilweise: 2, traegt_nicht: 3 };
  // schlechtestes Prüfergebnis (Gate 2) der Kanten, auf die ein Stichpunkt verweist
  function belVerdict(toks) {
    let worst = null;
    for (const id of relsForRefs(toks)) {
      const v = verdictOf(relById(id));
      if (v && (!worst || VERD_RANK[v] > VERD_RANK[worst])) worst = v;
    }
    return worst;
  }
  function renderAnswerText(text, inject) {
    const box = el("div", { class: "atext" });
    let list = null, section = null, curKey = "", shortSec = null;
    const target = () => section || box;
    for (const raw of cleanRaw(text).split(/\r?\n/)) {
      const line = raw.trimEnd();
      const hm = HEAD_RE.exec(line);
      if (hm) {
        list = null;
        const key = hm[1].toLowerCase().replace(" ", "-");
        curKey = key;
        const lab = hm[1][0].toUpperCase() + hm[1].slice(1).toLowerCase();
        section = el("div", { class: "asec " + key });
        if (key === "nicht-belegt") section.append(el("span", { class: "asec-ico", text: "i", "aria-hidden": "true" }));
        if (key === "kurzantwort" && !shortSec) shortSec = section;
        const body = el("div", { class: "asec-body" }, el("div", { class: "asec-title", text: lab }),
          key === "belege" ? el("div", { class: "bel-key", "aria-hidden": "true" }, el("span", {}, el("i", { class: "g2-ok" }), "trägt"), el("span", {}, el("i", { class: "g2-mid" }), "teilweise"),
            el("span", {}, el("i", { class: "g2-bad" }), "trägt nicht"), el("span", {}, el("i", { class: "none" }), "ungeprüft")) : null);
        section.append(body);
        box.append(section);
        section = body;
        if (hm[2].trim()) { const p = el("p"); renderInline(hm[2], p); hoverRefs(p, hm[2]); body.append(p); }
        continue;
      }
      const m = /^\s*[-*]\s+(.*)$/.exec(line);
      if (m) {
        if (!list) { list = el("ul", { class: curKey === "belege" ? "bel-list" : "" }); target().append(list); }
        let li;
        if (curKey === "belege") {
          // Stichpunkt links, Verweis-Chips rechts, bei Hover die Quelle als Mini-Chip
          const toks = [...new Set(tokensOf(m[1]))];
          const clean = m[1].replace(REF_RE, "").trim();
          const long = clean.length > 150;
          const clamp = el("span", { class: long ? "bel-clamp" : "" }); renderInline(clean, clamp);
          const txt = el("div", { class: "bel-txt" }, clamp);
          const moreBtn = long ? el("button", { type: "button", class: "link-btn bel-more", text: "mehr", "aria-expanded": "false",
            onclick: () => { const o = txt.classList.toggle("open"); moreBtn.textContent = o ? "weniger" : "mehr"; moreBtn.setAttribute("aria-expanded", String(o)); } }) : null;
          const refs = el("span", { class: "bel-refs" }, toks.map((t) => refChip(t)));
          const src = el("span", { class: "bel-src" });
          const v = belVerdict(toks), vt = v ? "KI-Prüfung: " + G2[v].label : "Noch nicht von der KI geprüft";
          li = el("li", { class: "bel" }, el("span", { class: "bel-dot " + (v ? G2[v].cls : "none"), role: "img", "aria-label": vt, title: vt }),
            el("div", { class: "bel-body" }, txt, moreBtn, refs, src));
          toks.forEach((t) => srcMini(t, src));
        } else { li = el("li"); renderInline(m[1], li); }
        hoverRefs(li, m[1]); list.append(li);
      } else {
        list = null;
        if (!line.trim()) continue;
        const p = el("p"); renderInline(line, p); hoverRefs(p, line); target().append(p);
      }
    }
    if (inject) { if (shortSec) shortSec.after(inject); else box.prepend(inject); }
    return box;
  }
  function renewButton(question) {
    return el("div", { class: "renew" }, el("button", { type: "button", class: "btn renew-btn", text: "Dazu neu recherchieren",
      title: "Öffnet Neue Recherche mit dieser Frage, startet nichts automatisch.", onclick: () => { closeDrawers(); openModal(question, { extend: true }); } }));
  }
  function renderScope() {
    const box = $("ask-scope"); clear(box);
    if (!S.data) return;
    const n = (S.data.sources || []).filter((s) => s.ok).length;
    box.append("Durchsucht nur die " + n + " geladenen Quellen dieser Untersuchung. Für neue Quellen: ",
      el("a", { href: "#", class: "scope-link", text: "Neue Recherche", onclick: (ev) => { ev.preventDefault(); closeDrawers(); openModal($("aq").value.trim()); } }), ".");
  }
  const syncModeCompact = () => $("mode-cards").classList.toggle("compact", S.busyAsk || S.latest.length > 0);
  function closeAnswer(rec) {
    const i = S.latest.indexOf(rec);
    if (i >= 0) S.latest.splice(i, 1);
    for (const n of [...document.querySelectorAll("#answers .answer")]) if (n._rec === rec) n.remove();
    if (S.focus && S.focus.src === rec) clearFocus(false);
    if (!S.latest.length) clear($("answers"));
    renderHistory(); renderFollowups(); syncModeCompact();
    announce("Antwort geschlossen");
  }
  function closeAllAnswers() {
    for (const rec of S.latest.slice()) closeAnswer(rec);
    clear($("answers"));
  }
  function answerCard(q, opts) {
    opts = opts || {};
    const ids = q.context_ids || [];
    const modeName = MODE_LABEL[q.mode] || "Antwort";
    let head = null;
    if (opts.closable) {
      let showBtn = null;
      if (opts.both) {
        showBtn = el("button", { type: "button", class: "btn small show-map", "aria-pressed": "false", text: "Auf Karte zeigen",
          title: "Hebt die Belege dieser Antwort auf der Karte hervor", onclick: () => setAnswerFocus(q) });
        showBtn._rec = q;
      }
      head = el("div", { class: "answer-head" }, el("span", { class: "mode-name" }, modeName, " ", el("small", { text: MODE_TECH[q.mode] || "" })), showBtn,
        el("button", { type: "button", class: "btn small close-answer", title: "Antwort schließen und zur ganzen Karte (Esc)", onclick: () => closeAnswer(q) },
          el("span", { "aria-hidden": "true", text: "×" }), " Antwort schließen"));
    }
    const meta = [modeName + " (" + (MODE_TECH[q.mode] || "RAG") + ")", ids.length + " Kontexte", (q.tokens_in || 0) + " / " + (q.tokens_out || 0) + " Tokens", cents(q.cost_usd),
      (q.latency_s !== null && q.latency_s !== undefined ? Number(q.latency_s).toFixed(1) : "-") + " s"];
    const plan = planForAnswer(q);
    const play = plan.stops.length ? el("div", { class: "play-row" }, playButton(() => startStory(planForAnswer(q), q.question)),
      el("span", { class: "small-text muted", text: plan.nChains > 1 && !plan.accumulate ? plural(plan.nChains, "Pfad", "Pfade") + " nacheinander" : plural(plan.stops.length, "Kante", "Kanten") + " nacheinander" })) : null;
    const card = el("div", { class: "answer" },
      head,
      el("div", { class: "answer-body" }, opts.question ? el("div", { class: "qline", text: q.question }) : null, renderAnswerText(q.answer, pathChains(q.paths))),
      play,
      el("details", { class: "meta-det" }, el("summary", { text: "Details: Modus, Kontexte, Kosten, Dauer" }), el("div", { class: "info", text: meta.join(" · ") })));
    card._rec = q;
    return card;
  }
  function renderHistory() {
    const h = $("history"); clear(h);
    const qs = ((S.data && S.data.questions) || []).filter((q) => !S.latest.includes(q));
    if (!qs.length) return;
    const wasOpen = h.dataset.open === "1";
    const d = el("details", { class: "hist", ontoggle: () => { h.dataset.open = d.open ? "1" : "0"; } }, el("summary", { text: "Frühere Fragen (" + qs.length + ")" }));
    if (wasOpen) d.open = true;
    for (const q of qs.slice().reverse()) {
      const item = el("details", { class: "hist-item", ontoggle: () => { if (item.open) focusAnswer(q); else if (S.focus && S.focus.src === q) clearFocus(false); } },
        el("summary", {}, el("span", { class: "hq", text: q.question }), el("span", { class: "chip", text: MODE_TECH[q.mode] || "RAG" })),
        answerCard(q, {}), hasGap(q.answer) ? renewButton(q.question) : null);
      d.append(item);
    }
    h.append(d);
  }
  const SKEL_STEPS = ["Kontext sammeln", "Belege prüfen", "Antwort formulieren"];
  function skeleton(label) {
    const steps = el("ol", { class: "skel-steps" }, SKEL_STEPS.map((t, i) => el("li", { class: i === 0 ? "active" : "", text: t })));
    const card = el("div", { class: "skel", role: "status", "aria-live": "polite" },
      label ? el("div", { class: "skel-mode", text: label }) : null, steps,
      el("div", { class: "skel-bars", "aria-hidden": "true" }, el("i", { class: "lg" }), el("i", { class: "lg" }), el("i"), el("i", { class: "sm" })));
    [1800, 4800].forEach((ms, k) => setTimeout(() => {
      if (!card.isConnected) return;
      [...steps.children].forEach((li, i) => { li.className = i <= k ? "done" : i === k + 1 ? "active" : ""; });
    }, ms));
    return card;
  }

  // ---- Vorschläge ----
  async function loadSuggestions(id) {
    let list = null;
    try {
      const r = await api("/api/investigations/" + id + "/suggestions");
      list = (r.suggestions || []).filter((x) => x && x.text);
    } catch (_) { list = null; }  // alter Server: Vorschläge aus dem Graphen bauen
    if (S.id !== id) return;
    S.sugg = list; S.suggFor = id;
    renderFollowups();
  }
  function fallbackSuggestions() {
    const out = [];
    if (!S.data || !S.cy) return out;
    const rels = S.data.relations;
    const direct = (a, b) => rels.some((r) => (r.subject_id === a && r.object_id === b) || (r.subject_id === b && r.object_id === a));
    const actors = centralActors();
    const pairs = [];
    for (let i = 0; i < actors.length && pairs.length < 2; i++) {
      for (let j = i + 1; j < actors.length && pairs.length < 2; j++) if (!direct(actors[i].id, actors[j].id)) pairs.push([actors[i], actors[j]]);
    }
    for (const [a, b] of pairs) out.push({ text: "Wie hängen " + a.name + " und " + b.name + " zusammen?", kind: "pfad" });
    const sup = new Map();
    for (const r of rels) if (r.predicate === "liefert_an") sup.set(r.subject_id, (sup.get(r.subject_id) || 0) + 1);
    const best = [...sup.entries()].sort((x, y) => y[1] - x[1])[0];
    if (best) { const e = entityById(best[0]); if (e) out.push({ text: "Wen beliefert " + e.name + "?", kind: "lieferant" }); }
    return out;
  }
  const modesNow = () => (S.mode === "both" ? ["graph", "rag"] : [S.mode]);
  function renderFollowups() {
    const box = $("followups"); if (!box) return;
    clear(box);
    if (!S.data || S.busyAsk) return;
    let list = S.sugg && S.sugg.length ? S.sugg : fallbackSuggestions();
    const norm = (t) => String(t || "").trim().toLowerCase();
    const asked = new Set((S.data.questions || []).map((q) => norm(q.question)));
    list = list.filter((x) => !asked.has(norm(x.text))).slice(0, 4);
    if (!list.length) return;
    const cost = S.mode === "both" ? "Stellt die Frage mit beiden Antwortarten. Kostet doppelt, je unter 1 Cent." : "Antwortet mit „" + MODE_LABEL[S.mode] + "“. Kostet unter 1 Cent.";
    box.append(el("div", { class: "sec-title", text: S.latest.length ? "Weiterfragen" : "Vorschläge zu dieser Karte" }),
      el("div", { class: "sugg" }, list.map((x) => el("button", { type: "button", class: "sugg-chip", title: cost, text: x.text,
        onclick: () => { $("aq").value = x.text; doAsk(modesNow()); } }))));
  }
  async function doAsk(modes) {
    if (S.id === null) { toast("Erst eine Untersuchung öffnen."); return; }
    const question = $("aq").value.trim();
    if (!question) { toast("Bitte eine Frage eingeben."); return; }
    if (S.busyAsk) return;
    const invId = S.id;  // Antwort nur anzeigen, wenn noch dieselbe Untersuchung offen ist
    const data = S.data;
    S.busyAsk = true; $("ask-btn").disabled = true; $("ask-btn").classList.add("loading");
    const out = $("answers"); clear(out);
    S.latest = []; renderHistory(); renderFollowups(); syncModeCompact();
    const slots = modes.map((m) => { const s = skeleton(modes.length > 1 ? MODE_LABEL[m] : ""); out.append(s); return s; });
    if (slots[0]) slots[0].scrollIntoView({ block: "start", behavior: reduced() ? "auto" : "smooth" });  // Antwort liegt sonst unter den Modus-Karten
    try {
      for (let i = 0; i < modes.length; i++) {
        const m = modes[i];
        if (S.id !== invId) break;
        $("ask-status").textContent = "Frage läuft (" + MODE_LABEL[m] + ")…";
        try {
          const r = await post("/api/investigations/" + invId + "/ask", { question, mode: m });
          if (S.id !== invId) break;
          const rec = { question, mode: m, answer: r.answer, context_ids: r.context_ids, tokens_in: r.tokens_in,
            tokens_out: r.tokens_out, cost_usd: r.cost_usd, latency_s: r.latency_s, paths: r.paths || [] };
          data.questions.push(rec); S.latest.push(rec);
          slots[i].replaceWith(answerCard(rec, { closable: true, both: modes.length > 1 }));
          if (modes.length === 1 || m === "graph") setAnswerFocus(rec);
          if (hasGap(rec.answer) && !out.querySelector(".renew")) out.append(renewButton(question));
        } catch (e) {
          if (S.id !== invId) break;
          slots[i].replaceWith(el("div", { class: "answer err", role: "alert" },
            el("div", { text: (modes.length > 1 ? MODE_LABEL[m] + ": " : "") + friendlyError(e) }),
            el("button", { type: "button", class: "btn small", text: "Erneut versuchen", onclick: () => { $("aq").value = question; doAsk(modes); } })));
        }
      }
      if (S.id === invId) {
        $("ask-status").textContent = ""; renderHistory();
        if (modes.length > 1 && S.latest.length && !S.latest.some((x) => x.mode === "graph")) setAnswerFocus(S.latest[0]);
      }
      loadList();
    } finally {
      S.busyAsk = false; $("ask-btn").disabled = false; $("ask-btn").classList.remove("loading");
      renderFollowups(); syncModeCompact();
    }
  }
  function setMode(mode) {
    S.mode = mode;
    for (const x of document.querySelectorAll("input[name=amode]")) x.checked = x.value === mode;
    if (S.data) renderFollowups();
  }

  // ---- Zeitraffer: die Karte wächst Schritt für Schritt (nur ein-/ausblenden, Positionen bleiben) ----
  function updateTlBtn() {
    const b = $("tl-btn");
    if (!b) return;
    if (!b.firstChild.firstChild) b.firstChild.append(svgIcon(["M17 13.5v21l18-10.5z"], 14));
    b.hidden = !S.data || !S.cy || !((S.data.steps || []).length >= 2 || (S.data.relations || []).length >= 15);
  }
  // Stufen der Karte: je Schritt (ab 2 Schritten mit Kanten) oder in 6 Wellen nach Grad der Knoten
  function tlPlan() {
    const cy = S.cy;
    const edges = cy.edges("[status]").not(".fhide").toArray();
    if (!edges.length) return null;
    const steps = S.data.steps || [];
    const idx = new Map(steps.map((s, i) => [s.id, i]));
    const stepIdx = (sid) => (sid === null || sid === undefined || !idx.has(sid) ? 0 : idx.get(sid));
    const relOf = (e) => relById(e.id().slice(1));
    const eStep = new Map(edges.map((e) => [e.id(), stepIdx((relOf(e) || {}).step_id)]));
    const used = [...new Set(eStep.values())].sort((a, b) => a - b);
    let mode, stages, eStage = new Map();
    if (used.length >= 2) {
      mode = "steps";
      stages = used.map((si) => ({ step: steps[si] }));
      for (const e of edges) eStage.set(e.id(), used.indexOf(eStep.get(e.id())));
    } else {
      mode = "waves";
      const sc = (e) => Math.max(S.deg.get(Number(e.source().id().slice(1))) || 0, S.deg.get(Number(e.target().id().slice(1))) || 0);
      const sorted = edges.slice().sort((a, b) => sc(b) - sc(a));
      const n = Math.min(6, sorted.length);
      stages = Array.from({ length: n }, () => ({}));
      sorted.forEach((e, i) => eStage.set(e.id(), Math.min(n - 1, Math.floor((i * n) / sorted.length))));
    }
    const last = stages.length - 1;
    const nStage = new Map();
    for (const e of edges) for (const nd of [e.source(), e.target()]) {
      const cur = nStage.get(nd.id());
      const v = eStage.get(e.id());
      if (cur === undefined || v < cur) nStage.set(nd.id(), v);
    }
    for (const nd of cy.nodes("[type]").not(".fhide").toArray()) {
      if (nStage.has(nd.id())) continue;
      let v = last;
      if (mode === "steps") {
        const own = stepIdx((entityById(Number(nd.id().slice(1))) || {}).step_id);
        const k = used.findIndex((si) => si >= own);
        v = k < 0 ? last : k;
      }
      nStage.set(nd.id(), v);
    }
    const els = stages.map(() => ({ nodes: cy.collection(), edges: cy.collection(), firms: 0 }));
    for (const e of edges) els[eStage.get(e.id())].edges = els[eStage.get(e.id())].edges.union(e);
    for (const nd of cy.nodes("[type]").not(".fhide").toArray()) {
      const st = els[nStage.get(nd.id())];
      st.nodes = st.nodes.union(nd);
      if (nd.data("type") === "unternehmen") st.firms++;
    }
    // Bündelknoten folgen ihrer Firma
    for (const be of cy.edges(".bedge").not(".fhide").toArray()) {
      const st = els[nStage.has(be.source().id()) ? nStage.get(be.source().id()) : last];
      st.nodes = st.nodes.union(be.target());
      st.edges = st.edges.union(be);
    }
    return { mode, stages: stages.map((s, i) => Object.assign(s, els[i])) };
  }
  function tlRender(t, i, f) {
    const cum = (k) => t.plan.stages.slice(0, k + 1).reduce((a, s) => [a[0] + s.firms, a[1] + s.nEdges], [0, 0]);
    const cur = cum(i), prev = i ? cum(i - 1) : [0, 0];
    const fi = Math.round(prev[0] + (cur[0] - prev[0]) * f), ki = Math.round(prev[1] + (cur[1] - prev[1]) * f);
    $("tl-count").textContent = "Firmen " + fi + " · Kanten " + ki;
  }
  function startTimelapse() {
    if (!S.cy || S.cy.destroyed() || S.tl) return;
    stopStory(true); clearPreview(); hideTip(); closeFilter(); closeExport();
    clearFocus(false); resetHighlight(); hoverNode(null);
    S.cy.stop(); fitView();
    const plan = tlPlan();
    if (!plan) { toast("Es gibt keine sichtbaren Kanten für den Zeitraffer."); return; }
    for (const st of plan.stages) st.nEdges = st.edges.filter("[status]").length;
    const n = plan.stages.length;
    const dur = Math.max(1400, Math.min(3200, Math.round(10000 / n)));
    const t = { plan, i: -1, dur, timers: [], tick: 0, t0: 0, pulse: null };
    S.tl = t;
    S.cy.batch(() => { for (const st of plan.stages) { st.nodes.addClass("tlhide"); st.edges.addClass("tlhide"); } });
    $("tl-btn").classList.add("active"); $("tl-box").hidden = false;
    const go = (i) => {
      if (S.tl !== t || !S.cy || S.cy.destroyed()) return;
      if (i >= n) { clearInterval(t.tick); tlRender(t, n - 1, 1); t.timers.push(setTimeout(() => { if (S.tl === t) stopTimelapse(); }, 1400)); return; }
      const st = plan.stages[i];
      t.i = i; t.t0 = performance.now();
      S.cy.batch(() => { st.nodes.removeClass("tlhide"); st.edges.removeClass("tlhide"); });
      if (t.pulse) t.pulse.removeClass("pulse");
      t.pulse = st.nodes.union(st.edges).addClass("pulse");
      const pulse = t.pulse;
      t.timers.push(setTimeout(() => pulse.removeClass("pulse"), reduced() ? 900 : 1300));
      const q = plan.mode === "steps" ? cut(st.step.question, 60) : "";
      $("tl-title").textContent = (plan.mode === "steps" ? "Schritt " : "Etappe ") + (i + 1) + " von " + n + (q ? ": " + q : "") + " · +" + st.nEdges + (st.nEdges === 1 ? " Kante" : " Kanten");
      clearInterval(t.tick);
      if (reduced()) { tlRender(t, i, 1); }
      else {
        tlRender(t, i, 0);
        t.tick = setInterval(() => { tlRender(t, i, Math.min(1, (performance.now() - t.t0) / (dur * 0.65))); }, 60);
      }
      t.timers.push(setTimeout(() => go(i + 1), dur));
    };
    go(0);
  }
  function stopTimelapse(silent) {
    const t = S.tl;
    if (!t) return;
    S.tl = null;
    clearInterval(t.tick); for (const x of t.timers) clearTimeout(x);
    $("tl-box").hidden = true; $("tl-btn").classList.remove("active");
    if (S.cy && !S.cy.destroyed()) S.cy.batch(() => { S.cy.elements(".tlhide, .pulse").removeClass("tlhide pulse"); });
    if (!silent) announce("Zeitraffer beendet");
  }

  // ---- Export / Import ----
  function closeExport() { $("export-pop").hidden = true; $("export-btn").setAttribute("aria-expanded", "false"); }
  function mapBg() {
    for (const n of [$("map-wrap"), document.body]) {
      const c = getComputedStyle(n).backgroundColor;
      if (c && c !== "transparent" && !/rgba\(.*,\s*0\)$/.test(c)) return c;
    }
    return theme() === "dark" ? "#0f1218" : "#ffffff";
  }
  function exportPng(full) {
    if (!S.cy || S.cy.destroyed() || S.id === null) { toast("Es ist keine Karte geöffnet."); return; }
    stopTimelapse(true);
    try {
      const opts = { output: "blob", full: !!full, scale: 2, bg: mapBg() };
      if (full) { opts.maxWidth = 8000; opts.maxHeight = 8000; }
      const blob = S.cy.png(opts);
      const d = new Date(), pad = (x) => String(x).padStart(2, "0");
      const name = "recherchekarte-" + S.id + "-" + d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + ".png";
      const url = URL.createObjectURL(blob);
      const a = el("a", { href: url, download: name });
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    } catch (e) { toast("Bild nicht möglich: " + friendlyError(e)); }
  }
  function doExport() {
    if (S.id === null) return;
    const a = el("a", { href: "/api/investigations/" + S.id + "/export", download: "recherche-" + S.id + ".json" });
    document.body.append(a); a.click(); a.remove();
  }
  async function doReport() {
    if (S.id === null) return;
    const id = S.id, btn = $("export-btn");
    btn.disabled = true;
    try {
      let res;
      try { res = await fetch("/api/investigations/" + id + "/report"); } catch (e) { const er = new Error("Server nicht erreichbar"); er.network = true; throw er; }
      if (!res.ok) {
        let msg = "Der Bericht konnte nicht erstellt werden (" + res.status + ").";
        try { const j = await res.json(); if (j.detail && typeof j.detail === "string") msg = j.detail; } catch (_) { /* kein JSON */ }
        throw new Error(msg);
      }
      const m = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(res.headers.get("Content-Disposition") || "");
      let name = "recherche-" + id + ".md";
      if (m) { try { name = decodeURIComponent(m[1]); } catch (_) { name = m[1]; } }
      const url = URL.createObjectURL(await res.blob());
      const a = el("a", { href: url, download: name });
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    } catch (e) { toast("Bericht nicht möglich: " + friendlyError(e)); }
    finally { btn.disabled = false; }
  }
  function onResize() {
    clearTimeout(onResize.t);
    onResize.t = setTimeout(() => {
      if (!S.cy || S.cy.destroyed()) return;
      S.cy.resize();
      if (!S.focus) fitView();
    }, 150);
  }
  // ---- Kurzhilfe und Startansicht ----
  const HELP_KEY = "rk_help_seen";
  function openHelp() { openOverlay("help-modal", $("help-ok")); }
  function closeHelp() {
    try { localStorage.setItem(HELP_KEY, "1"); } catch (_) { /* privater Modus */ }
    closeOverlay("help-modal", $("help-btn"));
  }
  function renderEmptyStart() {
    const box = $("empty"); clear(box);
    box.classList.add("start", "hero");
    const stepIco = (paths) => svgIcon(paths, 26);
    box.append(heroNet(),
      el("h3", { class: "hero-title", text: "Belegte Zusammenhänge statt Behauptungen" }),
      el("p", { class: "lead", text: "Stelle eine Frage nach Firmen und ihren Verbindungen. Die Karte zeigt nur, was in den Quellen mit Zitat steht." }),
      el("ol", { class: "hero-steps" },
        el("li", {}, el("span", { class: "hs-ico" }, stepIco(["M20 20m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0", "m27 27 8 8"])), el("b", { text: "Fragen" }), el("span", { text: "nach Beziehungen" })),
        el("li", {}, el("span", { class: "hs-ico" }, stepIco(["M14 8h16l6 6v26H14z", "M30 8v7h6M19 24h12M19 30h8"])), el("b", { text: "Belegen" }), el("span", { text: "mit wörtlichem Zitat" })),
        el("li", {}, el("span", { class: "hs-ico" }, stepIco(["M12 34a4 4 0 1 0 0.01 0", "M36 14a4 4 0 1 0 0.01 0", "M16 31c8-3 6-12 14-14"])), el("b", { text: "Verbinden" }), el("span", { text: "auch über Umwege" }))),
      el("button", { type: "button", id: "empty-new", class: "btn primary hero-btn", onclick: () => openModal() }, el("span", { "aria-hidden": "true", text: "+" }), " Neue Recherche"),
      el("div", { class: "eg-label", text: "Oder starte mit einer Beispielfrage" }),
      el("div", { class: "chips", id: "empty-examples" }, EXAMPLES.map((q) => el("button", { type: "button", class: "chip", text: q, onclick: () => openModal(q) }))));
    box.hidden = false;
  }
  // Kleines Beispielnetz: baut sich nacheinander auf und steht dann ruhig (statisch, kein echtes Ergebnis)
  function heroNet() {
    const L = 108, R = 452, ys = [26, 66, 106, 146];
    const sup = [["CATL", 0], ["Samsung SDI", 1], ["LG Energy", 2], ["Panasonic", 3]];
    const cus = [["BMW", 0, "marke"], ["Volkswagen", 1, "marke"], ["Mercedes-Benz", 2, "unternehmen"], ["Tesla", 3, "unternehmen"]];
    const edges = [[0, 0], [0, 2], [0, 3], [1, 0], [1, 1], [2, 1], [2, 2], [3, 3], [2, 3]];  // [Lieferant, Kunde]
    const svg = svgEl("svg", { viewBox: "0 0 560 172", class: "hero-net", role: "img",
      "aria-label": "Beispielnetz: Zulieferer und Autohersteller, BMW und Volkswagen sind über Samsung SDI verbunden" });
    const path = (a, b, cls, d, extra) => {
      const x1 = L, y1 = ys[a], x2 = R, y2 = ys[b], m = (x1 + x2) / 2;
      return svgEl("path", Object.assign({ d: "M" + x1 + "," + y1 + " C" + m + "," + y1 + " " + m + "," + y2 + " " + x2 + "," + y2, class: cls, pathLength: "1", style: "--d:" + d + "s" }, extra || {}));
    };
    edges.forEach(([s, c], k) => svg.append(path(s, c, "hn-edge", (0.55 + k * 0.07).toFixed(2))));
    svg.append(path(1, 0, "hn-hot", "1.8"), path(1, 1, "hn-hot", "1.95"));
    const node = (x, y, label, color, anchor, d, shape) => svgEl("g", { class: "hn-node", style: "--d:" + d + "s" },
      shape === "marke" ? svgEl("rect", { x: x - 6.5, y: y - 6.5, width: 13, height: 13, rx: 2, fill: color, transform: "rotate(45 " + x + " " + y + ")" })
        : svgEl("circle", { cx: x, cy: y, r: 7.5, fill: color }),
      svgEl("text", { x: anchor === "end" ? x - 15 : x + 15, y: y + 4, "text-anchor": anchor }, document.createTextNode(label)));
    sup.forEach(([n, i]) => svg.append(node(L, ys[i], n, "#2563eb", "end", (i * 0.09).toFixed(2))));
    cus.forEach(([n, i, t]) => svg.append(node(R, ys[i], n, t === "marke" ? "#ea580c" : "#2563eb", "start", (0.36 + i * 0.09).toFixed(2), t)));
    const cap = svgEl("g", { class: "hn-cap", style: "--d:2.5s" },
      svgEl("rect", { x: 162, y: 68, width: 236, height: 36, rx: 18, class: "hn-cap-bg" }),
      svgEl("text", { x: 280, y: 84, "text-anchor": "middle", class: "hn-cap-a" }, document.createTextNode("BMW ↔ Volkswagen")),
      svgEl("text", { x: 280, y: 96, "text-anchor": "middle", class: "hn-cap-b" }, document.createTextNode("kein direkter Beleg, verbunden über Samsung SDI")));
    svg.append(cap);
    return el("div", { class: "hero-net-wrap" }, svg, el("div", { class: "hero-cap small-text", text: "Beispielnetz, kein echtes Ergebnis" }));
  }
  function isTyping(t) { return !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable); }
  async function doImport(file) {
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      const r = await post("/api/import", data);
      await loadList(); openInvestigation(r.id);
    } catch (e) { toast("Import fehlgeschlagen: " + friendlyError(e)); }
    $("import-file").value = "";
  }

  // ---- Dunkelmodus ----
  function updateThemeBtn() {
    const dark = theme() === "dark", b = $("theme-btn");
    const t = dark ? "Hellmodus einschalten" : "Dunkelmodus einschalten";
    b.setAttribute("aria-label", t); b.title = t;
  }
  function setTheme(t, save) {
    document.documentElement.setAttribute("data-theme", t);
    if (save) { try { localStorage.setItem(THEME_KEY, t); } catch (_) { /* privater Modus */ } }
    syncPalette(); updateThemeBtn();
    if (S.cy && !S.cy.destroyed()) S.cy.style(cyStyles());
    if (S.data) buildLegend(); else renderEmptyStart();
  }
  // ---- Präsentationsmodus (Beamer): Taste P oder Knopf ----
  const PRESENT_KEY = "rk_present";
  function updatePresentBtn() {
    const on = isPresent(), b = $("present-btn");
    b.setAttribute("aria-pressed", String(on));
    const t = on ? "Präsentationsmodus beenden (P)" : "Präsentationsmodus einschalten (P)";
    b.setAttribute("aria-label", t); b.title = on ? "Präsentationsmodus beenden (P)" : "Präsentationsmodus (P)";
  }
  function setPresent(on, save) {
    document.documentElement.classList.toggle("present", on);
    if (save) { try { localStorage.setItem(PRESENT_KEY, on ? "1" : "0"); } catch (_) { /* privater Modus */ } }
    updatePresentBtn();
    closeDrawers();
    const cy = S.cy;
    if (cy && !cy.destroyed()) {
      cy.style(cyStyles());
      if (S.hubFontNow) S.hubFontNow();
      // Layout hat sich geändert (Liste weg, Panel schmaler): neu messen und einpassen, außer eine Ansicht ist in Fokus
      requestAnimationFrame(() => { if (cy.destroyed()) return; cy.resize(); if (!S.focus && !S.story && !S.tl) fitView(); });
    }
  }
  // ---- Start ----
  function init() {
    $("present-btn").addEventListener("click", () => setPresent(!isPresent(), true));
    updatePresentBtn();
    $("theme-btn").addEventListener("click", () => setTheme(theme() === "dark" ? "light" : "dark", true));
    updateThemeBtn();
    try {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (ev) => {
        let stored = null;
        try { stored = localStorage.getItem(THEME_KEY); } catch (_) { /* egal */ }
        if (stored !== "dark" && stored !== "light") setTheme(ev.matches ? "dark" : "light", false);
      });
    } catch (_) { /* ältere Browser */ }
    for (const b of document.querySelectorAll("#view-seg .seg-btn")) b.addEventListener("click", () => setView(b.dataset.view));
    $("firm-btn").addEventListener("click", () => setFirms(!S.firmsOnly));
    $("del-ok").addEventListener("click", confirmDelete);
    $("del-cancel").addEventListener("click", closeDel);
    $("del-close").addEventListener("click", closeDel);
    $("del-modal").addEventListener("mousedown", (ev) => { if (ev.target === $("del-modal")) closeDel(); });
    $("del-modal").addEventListener("keydown", (ev) => trapTab(ev, $("del-modal")));
    $("new-form").addEventListener("submit", startNew);
    for (const b of document.querySelectorAll("#modal-mode .seg-btn")) b.addEventListener("click", () => setModalMode(b.dataset.mm));
    $("brief-btn").addEventListener("click", () => { if ($("brief").hidden) loadBrief(false); else closeBrief(); });
    $("connect-btn").addEventListener("click", () => { if ($("connect-bar").hidden) openConnect(null); else $("connect-bar").hidden = true; });
    $("connect-close").addEventListener("click", () => { $("connect-bar").hidden = true; });
    $("connect-go").addEventListener("click", runConnect);
    wirePicker("c-from"); wirePicker("c-to");
    $("focus-clear").addEventListener("click", () => clearFocus(false));
    $("new-btn").addEventListener("click", () => { closeDrawers(); openModal(); });
    $("modal-mode").hidden = true;
    $("modal").addEventListener("keydown", (ev) => trapTab(ev, $("modal")));
    $("help-modal").addEventListener("keydown", (ev) => trapTab(ev, $("help-modal")));
    $("modal-close").addEventListener("click", closeModal);
    $("modal-cancel").addEventListener("click", closeModal);
    $("modal").addEventListener("mousedown", (ev) => { if (ev.target === $("modal")) closeModal(); });
    for (const q of EXAMPLES) {
      $("examples").append(el("button", { type: "button", class: "chip", text: q, onclick: () => { $("nq").value = q; $("nq").focus(); } }));
    }
    $("nn").addEventListener("input", () => { $("nn-out").textContent = $("nn").value; });
    $("import-btn").addEventListener("click", () => $("import-file").click());
    $("import-file").addEventListener("change", (ev) => doImport(ev.target.files[0]));
    $("export-btn").addEventListener("click", () => {
      const open = $("export-pop").hidden;
      closeFilter(); $("export-pop").hidden = !open; $("export-btn").setAttribute("aria-expanded", String(open));
    });
    $("export-json").addEventListener("click", () => { closeExport(); doExport(); });
    $("export-report").addEventListener("click", () => { closeExport(); doReport(); });
    $("export-png").addEventListener("click", () => { closeExport(); exportPng(false); });
    $("export-png-full").addEventListener("click", () => { closeExport(); exportPng(true); });
    $("tl-btn").addEventListener("click", () => { if (S.tl) stopTimelapse(); else startTimelapse(); });
    $("tl-stop").addEventListener("click", () => stopTimelapse());
    $("help-btn").addEventListener("click", openHelp);
    $("help-close").addEventListener("click", closeHelp);
    $("help-ok").addEventListener("click", closeHelp);
    $("help-modal").addEventListener("mousedown", (ev) => { if (ev.target === $("help-modal")) closeHelp(); });
    renderEmptyStart();
    $("filter-btn").addEventListener("click", () => {
      const open = $("filter-pop").hidden;
      $("filter-pop").hidden = !open; $("filter-btn").setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("mousedown", (ev) => {
      if (!$("filter-pop").hidden && !$("filter-wrap").contains(ev.target)) closeFilter();
      if (!$("export-pop").hidden && !$("export-wrap").contains(ev.target)) closeExport();
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
      const overlay = !$("modal").hidden || !$("help-modal").hidden || !$("del-modal").hidden;
      if (S.tl && ev.key === "Escape") { ev.preventDefault(); stopTimelapse(); return; }
      if (S.story && !overlay && (ev.key === "Escape" || !isTyping(ev.target))) {
        const k = ev.key;
        if (k === "Escape") { ev.preventDefault(); stopStory(false); return; }
        if (k === " " || k === "Spacebar") { ev.preventDefault(); storyToggle(); return; }
        if (k === "ArrowRight") { ev.preventDefault(); storyNext(false); return; }
        if (k === "ArrowLeft") { ev.preventDefault(); storyPrev(); return; }
      }
      if (ev.key !== "Escape") {
        if (isTyping(ev.target) || overlay) return;
        if (ev.key === "/" && S.data) { ev.preventDefault(); $("search").focus(); }
        else if (ev.key.toLowerCase() === "n") { ev.preventDefault(); closeDrawers(); openModal(); }
        else if (ev.key.toLowerCase() === "p") { ev.preventDefault(); setPresent(!isPresent(), true); }
        return;
      }
      if (!$("del-modal").hidden) closeDel();
      else if (!$("help-modal").hidden) closeHelp();
      else if (!$("modal").hidden) closeModal(); else if (!$("filter-pop").hidden) closeFilter();
      else if (!$("export-pop").hidden) closeExport();
      else if (!$("connect-bar").hidden) $("connect-bar").hidden = true;
      else if (!$("brief").hidden) closeBrief();
      else if (S.focus && S.latest.includes(S.focus.src)) closeAllAnswers();
      else if (S.focus) clearFocus(false);
      else if (S.cy && S.cy.elements(":selected").nonempty()) { S.cy.elements().unselect(); resetHighlight(); clearPeek(); resetBeleg(); }
      else if (S.latest.length) closeAllAnswers();
      else closeDrawers();
    });
    const tabs = [...document.querySelectorAll(".tab")];
    tabs.forEach((t, i) => {
      t.addEventListener("click", () => {
        if (t.dataset.tab === "beleg" && t.classList.contains("active")) resetBeleg();
        switchTab(t.dataset.tab);
      });
      t.addEventListener("keydown", (ev) => {
        const n = tabs.length;
        const j = ev.key === "ArrowRight" ? (i + 1) % n : ev.key === "ArrowLeft" ? (i - 1 + n) % n : ev.key === "Home" ? 0 : ev.key === "End" ? n - 1 : null;
        if (j === null) return;
        ev.preventDefault(); tabs[j].focus(); switchTab(tabs[j].dataset.tab);
      });
    });
    switchTab("beleg");
    for (const x of document.querySelectorAll("input[name=amode]")) x.addEventListener("change", () => { if (x.checked) setMode(x.value); });
    setMode("graph");
    $("ask-form").addEventListener("submit", (ev) => { ev.preventDefault(); doAsk(modesNow()); });
    $("aq").addEventListener("keydown", (ev) => { if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); $("ask-form").requestSubmit(); } });
    $("menu-btn").addEventListener("click", () => { $("left").classList.add("open"); syncScrim(); });
    $("panel-btn").addEventListener("click", () => { $("right").classList.add("open"); syncScrim(); });
    $("panel-close").addEventListener("click", closeDrawers);
    $("scrim").addEventListener("click", closeDrawers);
    $("zoom-in").addEventListener("click", () => zoomBy(1.3));
    $("zoom-out").addEventListener("click", () => zoomBy(1 / 1.3));
    $("zoom-fit").addEventListener("click", fitView);
    $("search").addEventListener("input", renderSearch);
    $("search").addEventListener("focus", renderSearch);
    $("search").addEventListener("blur", () => { $("search-res").hidden = true; });
    $("search").addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") { const h = searchHits($("search").value); if (h.length) { ev.preventDefault(); pickSearch(h[0].id); } }
      if (ev.key === "Escape") { $("search").value = ""; $("search-res").hidden = true; $("search").blur(); ev.stopPropagation(); }
    });
    $("legend-toggle").addEventListener("click", () => setLegendOpen($("legend-box").classList.contains("collapsed")));
    $("story-prev").addEventListener("click", storyPrev);
    $("story-next").addEventListener("click", () => storyNext(false));
    $("story-pause").addEventListener("click", storyToggle);
    $("story-close").addEventListener("click", () => stopStory(false));
    $("story-dots").addEventListener("click", (ev) => { const i = [...$("story-dots").children].indexOf(ev.target); if (i >= 0) storyGo(i); });
    document.addEventListener("keyup", (ev) => { if (S.story && (ev.key === " " || ev.key === "Spacebar")) ev.preventDefault(); });
    resetBeleg();
    window.addEventListener("resize", onResize);
    loadList();
    // Direktlink: /#5 öffnet Untersuchung 5 (für Demo und Screenshots)
    const fromHash = () => { const n = parseInt(location.hash.slice(1), 10); if (n > 0) openInvestigation(n); };
    window.addEventListener("hashchange", fromHash);
    fromHash();
    // Erster Besuch ohne offene Untersuchung: Kurzhilfe einmal zeigen
    let seen = true;
    try { seen = localStorage.getItem(HELP_KEY) === "1"; } catch (_) { seen = true; }
    if (!seen && !(parseInt(location.hash.slice(1), 10) > 0)) openHelp();
  }
  init();
})();
