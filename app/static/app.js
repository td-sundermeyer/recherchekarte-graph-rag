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
  const EXAMPLES = [
    "Welche Kunden hat TSMC und wer konkurriert mit TSMC in der Chipfertigung?",
    "Welche Zulieferer liefern Bildsensoren an Sony, Canon und Nikon?",
    "Mit welchen Unternehmen kooperiert Siemens Energy?",
  ];
  const STEPS = ["Suche", "Laden", "Abschnitte", "Extraktion", "Speichern"];
  const MODE_HINT = {
    rag: "Antwort aus den passendsten Textabschnitten der Quellen.",
    graph: "Antwort aus den Kanten und Belegen der Karte.",
    both: "Dieselbe Frage in beiden Modi. Kostet doppelt.",
  };
  const MODE_LABEL = { rag: "RAG", graph: "Graph" };
  const DECISION_LABEL = { bestaetigt: "bestätigt", verworfen: "verworfen" };

  // ---- Zustand ----
  const S = { id: null, data: null, cy: null, mode: "rag", poll: null, busyAsk: false, latest: [], chunks: new Map(),
    hidden: { type: new Set(), pred: new Set(), status: new Set() }, hideRej: false, hideIso: true };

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
  function toast(msg) {
    const t = $("toast");
    t.textContent = msg; t.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { t.hidden = true; }, 7000);
  }
  async function api(path, opts) {
    let res;
    try { res = await fetch(path, opts); } catch (e) { throw new Error("Server nicht erreichbar"); }
    if (!res.ok) {
      let msg = res.status + " " + res.statusText;
      try {
        const j = await res.json();
        if (j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
      } catch (_) { /* kein JSON */ }
      throw new Error(msg);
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
  function cut(s, n) { s = (s || "").replace(/\s+/g, " "); return s.length > n ? s.slice(0, n - 1) + "…" : s; }
  function predLabel(p) { return PRED[p] || p || ""; }
  function badge(status) {
    return el("span", { class: "badge " + status, text: (STATUS[status] || { label: status }).label });
  }
  function domainOf(url) {
    try { return new URL(url).hostname.replace(/^www\./, ""); } catch (_) { return ""; }
  }
  const narrow = () => window.matchMedia("(max-width: 1100px)").matches;
  const mobile = () => window.matchMedia("(max-width: 760px)").matches;

  // ---- Schubladen und Overlays ----
  function syncScrim() { $("scrim").hidden = !($("right").classList.contains("open") || $("left").classList.contains("open")); }
  function openDrawer() { if (narrow()) { $("right").classList.add("open"); syncScrim(); } }
  function closeDrawers() { $("right").classList.remove("open"); $("left").classList.remove("open"); syncScrim(); }
  function openModal(prefill) {
    $("new-error").hidden = true;
    if (typeof prefill === "string") $("nq").value = prefill;
    $("modal").hidden = false;
    $("nq").focus();
  }
  function closeModal() { $("modal").hidden = true; $("new-btn").focus(); }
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
        const li = el("li", { class: r.id === S.id ? "active" : "", title: r.question, tabindex: "0", role: "button",
          onclick: () => { closeDrawers(); openFromList(r); },
          onkeydown: (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); closeDrawers(); openFromList(r); } } },
          el("span", { class: "q", text: r.question }),
          el("span", { class: "meta" }, running || failed ? el("i", { class: "sdot " + r.status }) : null, meta.join(" · ")));
        ul.append(li);
      }
    } catch (e) { toast("Liste: " + e.message); }
    try {
      const c = await api("/api/costs");
      $("total-cost").textContent = "Gesamt " + (c.total_usd * 100).toFixed(2) + " ct";
      $("total-cost").title = c.total_usd.toFixed(4) + " USD";
    } catch (_) { /* nicht kritisch */ }
  }
  function openFromList(r) {
    if (r.status === "laeuft") { showProgress("laeuft", r.step || ""); pollStatus(r.id, true); return; }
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
    $("start-btn").disabled = true;
    try {
      const r = await post("/api/investigations", { question, n_sources: isNaN(n) ? 10 : n, urls });
      closeModal();
      showProgress("laeuft", "Gestartet");
      pollStatus(r.id);
      loadList();
    } catch (e) {
      err.textContent = e.message; err.hidden = false;
      $("start-btn").disabled = false;
    }
  }
  function stageOf(step) {
    const s = step || "";
    if (/Speicher/i.test(s)) return 4;
    if (/Extraktion/i.test(s)) return 3;
    if (/Chunk|Abschnitt/i.test(s)) return 2;
    if (/geladen|lade |Seiten/i.test(s)) return 1;
    return 0;
  }
  function showProgress(status, text) {
    const p = $("progress");
    p.hidden = false; clear(p);
    const failed = status === "fehler";
    const stage = status === "fertig" ? STEPS.length : stageOf(text);
    const card = el("div", { class: "progress-card" + (failed ? " error" : "") },
      el("h3", { text: failed ? "Recherche fehlgeschlagen" : status === "fertig" ? "Recherche abgeschlossen" : "Recherche läuft" }),
      el("div", { class: "muted small-text", text: failed ? "Die Pipeline wurde abgebrochen." : "Das dauert meist ein bis zwei Minuten." }),
      failed ? null : el("ol", { class: "steps" }, STEPS.map((s, i) =>
        el("li", { class: i < stage ? "done" : i === stage ? "active" : "", text: s }))),
      el("div", { class: "step-raw", text: text || "…" }),
      failed ? el("button", { type: "button", class: "btn", text: "Schließen", onclick: () => { p.hidden = true; } }) : null);
    p.append(card);
  }
  function pollStatus(id, fromList) {
    clearInterval(S.poll);
    $("start-btn").disabled = true;
    const deadline = Date.now() + 10 * 60 * 1000;  // nach 10 Minuten aufgeben
    const tick = async () => {
      if (Date.now() > deadline) {
        clearInterval(S.poll);
        showProgress("fehler", "Zeitüberschreitung im Browser (10 Minuten). Prüfe die Liste, ob die Untersuchung noch läuft.");
        $("start-btn").disabled = false; loadList();
        return;
      }
      try {
        const s = await api("/api/investigations/" + id + "/status");
        if (s.status === "fertig") {
          clearInterval(S.poll); $("start-btn").disabled = false;
          await loadList(); openInvestigation(id);
        } else if (s.status === "fehler") {
          clearInterval(S.poll); showProgress("fehler", s.error || "unbekannt");
          $("start-btn").disabled = false; loadList();
        } else showProgress("laeuft", s.step || "");
      } catch (e) { showProgress("laeuft", "Status nicht abrufbar (" + e.message + ")"); }
    };
    S.poll = setInterval(tick, 1500);
    tick();
  }

  // ---- Untersuchung laden und Karte ----
  function placeholder(icon, title, text) {
    return el("div", { class: "placeholder" }, svgIcon(icon, 40), el("strong", { text: title }), el("span", { class: "small-text", text }));
  }
  function resetBeleg() {
    const box = $("beleg"); clear(box);
    box.append(placeholder(["M10 36 24 12l14 24", "M16 28h16"], "Nichts ausgewählt", "Klicke auf eine Kante oder einen Knoten der Karte, um die Belege zu sehen."));
  }
  async function openInvestigation(id) {
    try {
      const data = await api("/api/investigations/" + id);
      S.id = id; S.data = data; S.latest = [];
      S.hidden = { type: new Set(), pred: new Set(), status: new Set() }; S.hideRej = false; S.hideIso = true;
      $("progress").hidden = true;
      if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
      renderHead(); renderFilters(); renderMap(); renderHistory(); renderScope();
      clear($("answers")); $("ask-status").textContent = "";
      resetBeleg();
      for (const li of $("inv-list").children) li.classList.remove("active");
      loadList();
    } catch (e) { toast("Laden fehlgeschlagen: " + e.message); }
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
      conflictsOf(r.id).length ? "conflict" : ""].filter(Boolean).join(" ");
  }
  function edgeLabel(r) {
    return (conflictsOf(r.id).length ? "⚠ " : "") + predLabel(r.predicate) + (r.zeitbezug === "historisch" ? " (hist.)" : "")
      + (r.user_decision === "verworfen" ? " (verworfen)" : "");
  }
  function refreshEdgeState() {
    if (!S.cy) return;
    S.cy.batch(() => {
      for (const r of S.data.relations) {
        const e = S.cy.getElementById("k" + r.id);
        if (e.empty()) continue;
        e.removeClass("rejected confirmed conflict").addClass(edgeClasses(r));
        e.data("label", edgeLabel(r));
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
    const rej = el("input", { type: "checkbox" });
    rej.addEventListener("change", () => { S.hideRej = rej.checked; applyFilters(); });
    // Knoten ohne sichtbare Kante standardmäßig aus, sonst stehen viele Einzelknoten aus Randquellen herum
    const iso = el("input", { type: "checkbox" });
    iso.checked = S.hideIso;
    iso.addEventListener("change", () => { S.hideIso = iso.checked; applyFilters(true); });
    f.append(grp("Anzeige", [el("label", {}, rej, "verworfene ausblenden"), el("label", {}, iso, "Knoten ohne Kante ausblenden")], true));
    updateFilterCount();
  }
  function updateFilterCount() {
    const n = S.hidden.type.size + S.hidden.pred.size + S.hidden.status.size + (S.hideRej ? 1 : 0);
    const l = $("filter-label"); l.textContent = "Filter";
    if (n) l.append(" ", el("span", { class: "count", text: String(n) }));
  }
  function applyFilters(fit) {
    if (!S.cy) return;
    S.cy.batch(() => {
      S.cy.nodes().forEach((n) => n.toggleClass("fhide", S.hidden.type.has(n.data("type"))));
      for (const r of S.data.relations) {
        const e = S.cy.getElementById("k" + r.id);
        if (e.empty()) continue;
        const hide = S.hidden.pred.has(r.predicate) || S.hidden.status.has(r.status)
          || (S.hideRej && r.user_decision === "verworfen")
          || e.source().hasClass("fhide") || e.target().hasClass("fhide");
        e.toggleClass("fhide", hide);
      }
      if (S.hideIso) {
        S.cy.nodes().forEach((n) => {
          if (!n.hasClass("fhide") && n.connectedEdges().filter((e) => !e.hasClass("fhide")).empty()) n.addClass("fhide");
        });
      }
    });
    updateFilterCount();
    if (fit) fitView();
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
    $("head-sub").textContent = [fmtDate(inv.created_at, false), "Untersuchung " + inv.id].join(" · ") + (inv.prompt_version ? " · Prompt " + inv.prompt_version : "");
    $("filter-wrap").hidden = false; $("export-btn").hidden = false;
    $("search-box").hidden = false; $("legend-box").hidden = false; $("zoom-box").hidden = false;
    const m = $("metrics"); clear(m); m.hidden = false;
    const okSrc = st.n_sources_ok !== undefined ? st.n_sources_ok : sources.filter((s) => s.ok).length;
    const total = relations.length;
    const pct = (n) => (total ? Math.round((n / total) * 100) + " %" : "");
    const nConf = (S.data.conflicts || []).length;
    const gate = st.gate_quote === null || st.gate_quote === undefined ? "" : "Gate-Quote " + Math.round(st.gate_quote * 100) + " %";
    m.append(
      tile("Kanten", total),
      tile("Belegt", c.belegt, "ok", pct(c.belegt), gate || "Zitat wörtlich in der Quelle"),
      tile("Unscharf", c.belegt_unscharf, "", pct(c.belegt_unscharf)),
      tile("Quellen", okSrc + "/" + sources.length, "", "", "Quellen erfolgreich geladen"),
      tile("Kosten", cents(inv.cost_usd)),
      tile("Laufzeit", inv.runtime_s !== null && inv.runtime_s !== undefined ? Math.round(inv.runtime_s) + " s" : "-", "", "", inv.prompt_version ? "Prompt " + inv.prompt_version : ""),
      ...(nConf ? [tile("Widersprüche", nConf, "warn", "", "Mögliche Widersprüche zwischen Kanten")] : []));
    const lg = $("legend"); clear(lg);
    for (const t of Object.values(TYPE_STYLE)) {
      lg.append(el("span", {}, el("i", { class: "dot", style: "background:" + t.color + ";border-radius:" + (t.shape === "ellipse" ? "50%" : "2px") }), t.label));
    }
    for (const k of ["belegt", "belegt_unscharf", "unbelegt"]) {
      const s = STATUS[k];
      lg.append(el("span", {}, el("i", { class: "line", style: "border-top-color:" + s.edge + ";border-top-style:" + (s.dashed ? "dashed" : "solid") }), s.label));
    }
    // Gegen Automation Bias: Qualitätsprobe 05.10. zeigte, dass ein gefundenes Zitat die Aussage nicht immer trägt
    lg.append(el("span", { class: "note", text: "„belegt“ heißt: Zitat steht wörtlich in der Quelle. Ob es die Beziehung trägt, bitte im Beleg prüfen." }));
  }

  function renderMap() {
    const { entities, relations } = S.data;
    $("empty").hidden = entities.length > 0;
    if (S.cy) { S.cy.destroy(); S.cy = null; }
    if (!entities.length) {
      clear($("empty"));
      $("empty").append(el("p", { text: "Diese Untersuchung hat keine Entitäten." })); $("empty").hidden = false; return;
    }
    const deg = new Map();
    for (const r of relations) {
      deg.set(r.subject_id, (deg.get(r.subject_id) || 0) + 1);
      deg.set(r.object_id, (deg.get(r.object_id) || 0) + 1);
    }
    const els = [];
    for (const e of entities) {
      els.push({ data: { id: "e" + e.id, name: e.name, type: e.type, size: 26 + Math.min(deg.get(e.id) || 0, 12) * 3.2 } });
    }
    for (const r of relations) {
      els.push({ data: { id: "k" + r.id, source: "e" + r.subject_id, target: "e" + r.object_id, status: r.status,
        label: edgeLabel(r) }, classes: edgeClasses(r) });
    }
    const nodeStyles = Object.entries(TYPE_STYLE).map(([t, s]) => ({
      selector: 'node[type = "' + t + '"]', style: { "background-color": s.color, shape: s.shape } }));
    S.cy = cytoscape({
      container: $("cy"), elements: els, wheelSensitivity: 0.3, minZoom: 0.15, maxZoom: 3,
      style: [
        { selector: "node", style: { label: "data(name)", "font-size": 13, "font-weight": 500, color: "#1f2430", "text-valign": "bottom", "text-margin-y": 5,
          "min-zoomed-font-size": 6, "text-wrap": "wrap", "text-max-width": 100, width: "data(size)", height: "data(size)", "background-color": "#6b7280",
          "border-width": 2, "border-color": "#ffffff", "text-outline-color": "#f4f5f8", "text-outline-width": 3, "text-outline-opacity": 1 } },
        ...nodeStyles,
        { selector: "edge", style: { width: 1.8, "curve-style": "bezier", "target-arrow-shape": "triangle", "arrow-scale": 0.8,
          label: "data(label)", "font-size": 10, color: "#374151", "text-rotation": "autorotate", "text-background-color": "#ffffff",
          "text-background-opacity": 0.95, "text-background-padding": 2, "text-background-shape": "roundrectangle", "text-opacity": 0, "min-zoomed-font-size": 7,
          "line-color": STATUS.belegt.edge, "target-arrow-color": STATUS.belegt.edge } },
        { selector: 'edge[status = "belegt_unscharf"]', style: { "line-color": STATUS.belegt_unscharf.edge, "target-arrow-color": STATUS.belegt_unscharf.edge } },
        { selector: 'edge[status = "unbelegt"]', style: { "line-style": "dashed", "line-color": STATUS.unbelegt.edge, "target-arrow-color": STATUS.unbelegt.edge, width: 1.5 } },
        { selector: "edge.confirmed", style: { width: 3.6 } },
        { selector: "edge.conflict", style: { "underlay-color": "#d92d20", "underlay-opacity": 0.3, "underlay-padding": 5, color: "#b42318" } },
        { selector: "edge.rejected", style: { opacity: 0.25 } },
        { selector: ".faded", style: { opacity: 0.12 } },
        { selector: ".fhide", style: { display: "none" } },
        { selector: "node:selected, edge:selected", style: { "overlay-color": "#4f46e5", "overlay-opacity": 0.16, "overlay-padding": 6 } },
        { selector: ".hl", style: { opacity: 1 } },
        { selector: "edge.rejected.hl", style: { opacity: 0.5 } },
        { selector: "edge.hl, edge.hover, edge:selected", style: { "text-opacity": 1, "z-index": 10 } },
        { selector: "edge.hl", style: { width: 3 } },
        { selector: "edge.confirmed.hl", style: { width: 4.4 } },
      ],
      layout: { name: "preset" },
    });
    window.__cy = S.cy; // Debug-Referenz für den E2E-Test
    S.cy.on("mouseover", "edge", (ev) => ev.target.addClass("hover"));
    S.cy.on("mouseout", "edge", (ev) => ev.target.removeClass("hover"));
    S.cy.on("tap", "node", (ev) => { highlightNode(ev.target); showNode(ev.target.data("id").slice(1)); });
    S.cy.on("tap", "edge", (ev) => { selectEdge(parseInt(ev.target.id().slice(1), 10), false); });
    S.cy.on("tap", (ev) => { if (ev.target === S.cy) resetHighlight(); });
    applyFilters();
    S.cy.resize();
    // Layout nur über sichtbare Elemente, damit ausgeblendete Einzelknoten keinen Platz belegen
    layoutComponents();
    fitView();
    setTimeout(fitView, 60);
  }
  // Jede Komponente einzeln mit cose layouten, die größte in die Mitte, kleinere abwechselnd links und rechts stapeln
  function layoutComponents() {
    const comps = S.cy.elements().not(".fhide").components().sort((x, y) => y.nodes().length - x.nodes().length);
    const boxes = comps.map((c) => {
      const f = Math.min(2.4, Math.max(1, Math.sqrt(c.nodes().length / 22)));  // große Komponenten brauchen mehr Luft
      c.layout({ name: "cose", animate: false, randomize: true, fit: false, nodeRepulsion: () => 7000 * f * f, idealEdgeLength: () => 78 * f,
        edgeElasticity: () => 100, nodeOverlap: 24, gravity: 1.2, numIter: 2500, padding: 10 }).run();
      return c.boundingBox({ includeLabels: true });
    });
    if (!comps.length) return;
    const GAP = 36;
    const move = (c, bb, cx, cy) => c.nodes().positions((n) => {
      const p = n.position();
      return { x: p.x - (bb.x1 + bb.x2) / 2 + cx, y: p.y - (bb.y1 + bb.y2) / 2 + cy };
    });
    move(comps[0], boxes[0], 0, 0);
    const half = (boxes[0].w || (boxes[0].x2 - boxes[0].x1)) / 2;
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
        move(it.c, it.bb, col.x * (half + GAP + it.w / 2), y + it.h / 2);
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
    const hood = n.closedNeighborhood();
    S.cy.elements().not(hood).addClass("faded");
    hood.addClass("hl");
    n.select();
  }
  function highlightEdge(e) {
    resetHighlight();
    const keep = e.connectedNodes().union(e);
    S.cy.elements().not(keep).addClass("faded");
    keep.addClass("hl");
    e.select();
  }

  // ---- Zoom und Suche ----
  function zoomBy(f) {
    if (!S.cy) return;
    const w = S.cy.width(), h = S.cy.height();
    S.cy.animate({ zoom: { level: Math.max(S.cy.minZoom(), Math.min(S.cy.maxZoom(), S.cy.zoom() * f)), renderedPosition: { x: w / 2, y: h / 2 } }, duration: 150 });
  }
  function searchHits(q) {
    q = q.trim().toLowerCase();
    if (!q || !S.cy) return [];
    return S.data.entities.filter((e) => {
      const n = S.cy.getElementById("e" + e.id);
      if (n.empty() || n.hasClass("fhide")) return false;
      return e.name.toLowerCase().includes(q) || (e.aliases || []).some((a) => String(a).toLowerCase().includes(q));
    }).slice(0, 7);
  }
  function focusEntity(id) {
    const n = S.cy && S.cy.getElementById("e" + id);
    if (!n || n.empty()) return;
    highlightNode(n); showNode(id);
    S.cy.animate({ center: { eles: n }, zoom: Math.max(S.cy.zoom(), 1.1), duration: 250 });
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
    for (const t of document.querySelectorAll(".tab")) t.classList.toggle("active", t.dataset.tab === name);
    $("tab-beleg").hidden = name !== "beleg";
    $("tab-fragen").hidden = name !== "fragen";
  }
  function entityById(id) { return S.data.entities.find((e) => e.id === Number(id)); }
  function relById(id) { return S.data.relations.find((r) => r.id === Number(id)); }

  function selectEdge(relId, fromRef) {
    const r = relById(relId);
    if (!r) { toast("Kante K" + relId + " ist in dieser Untersuchung nicht vorhanden."); return; }
    if (S.cy) { const e = S.cy.getElementById("k" + relId); if (e.nonempty()) { highlightEdge(e); if (fromRef) S.cy.animate({ center: { eles: e }, duration: 200 }); } }
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const st = STATUS[r.status] || { label: r.status, note: "" };
    box.append(
      el("h2", { class: "triple" }, r.subject_name, el("span", { class: "arrow", text: "→" }),
        el("span", { class: "chip pred", text: predLabel(r.predicate) }), el("span", { class: "arrow", text: "→" }), r.object_name),
      el("div", { class: "status-row" }, badge(r.status), el("span", { class: "status-note", text: st.note }),
        r.zeitbezug ? el("span", { class: "chip" + (r.zeitbezug === "historisch" ? " hist" : ""), text: "Zeitbezug: " + r.zeitbezug }) : null),
      el("dl", { class: "kv" },
        el("dt", { text: "Kante" }), el("dd", { text: "K" + r.id }),
        el("dt", { text: "Prüfung" }), el("dd", {}, r.user_decision === "verworfen"
          ? el("span", { class: "tag-rej", text: "verworfen" }) : (DECISION_LABEL[r.user_decision] || "offen"))),
      el("div", { class: "dec-row", role: "group", "aria-label": "Prüfung" },
        el("button", { type: "button", class: "btn small" + (r.user_decision === "bestaetigt" ? " dec-on" : ""), text: "Bestätigen",
          onclick: () => decide(r.id, "bestaetigt") }),
        el("button", { type: "button", class: "btn small" + (r.user_decision === "verworfen" ? " dec-on" : ""), text: "Verwerfen",
          onclick: () => decide(r.id, "verworfen") }),
        el("button", { type: "button", class: "btn small", text: "Zurücksetzen", disabled: !r.user_decision, onclick: () => decide(r.id, null) })));
    for (const c of conflictsOf(r.id)) {
      box.append(el("div", { class: "warn-box" }, "Möglicher Widerspruch mit ",
        el("button", { type: "button", class: "ref", title: "Kante öffnen", text: "Kante " + c.other, "data-ref": "K" + c.other,
          onclick: () => selectEdge(c.other, true) }), ": " + c.grund));
    }
    box.append(el("div", { class: "sec-title", text: "Belege (" + r.evidences.length + ")" }));
    if (!r.evidences.length) box.append(el("p", { class: "muted", text: "Keine Evidenz gespeichert." }));
    for (const ev of r.evidences) {
      const okUrl = ev.source_url && /^https?:\/\//i.test(ev.source_url);
      box.append(el("div", { class: "ev" },
        el("blockquote", { text: "„" + ev.quote + "“" }),
        el("div", { class: "src" }, el("b", { text: domainOf(ev.source_url) || "Quelle" }), " ", el("span", { text: ev.source_title || "(ohne Titel)" })),
        el("div", { class: "foot" },
          el("span", { text: "Abgerufen " + fmtDate(ev.source_fetched_at) + " · Abschnitt A" + ev.chunk_id }),
          badge(ev.gate_status)),
        okUrl ? el("div", { class: "foot" }, el("a", { href: ev.source_url, target: "_blank", rel: "noopener noreferrer", text: "Quelle öffnen ↗" })) : null));
    }
  }

  async function decide(relId, decision) {
    try {
      await post("/api/relations/" + relId + "/decision", { decision });
      const data = await api("/api/investigations/" + S.id);
      S.data.relations = data.relations; S.data.conflicts = data.conflicts;
      renderHead(); refreshEdgeState(); selectEdge(relId, false);
    } catch (e) { toast("Entscheidung fehlgeschlagen: " + e.message); }
  }

  function showNode(entId) {
    const e = entityById(entId);
    if (!e) return;
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const ts = TYPE_STYLE[e.type];
    const rels = S.data.relations.filter((r) => r.subject_id === e.id || r.object_id === e.id);
    const aliases = e.aliases || [];
    box.append(
      el("h2", { text: e.name }),
      el("dl", { class: "kv", style: "margin-top:12px" },
        el("dt", { text: "Typ" }), el("dd", {}, el("span", { class: "chip", style: ts ? "background:" + ts.color + "1f;color:" + ts.color : "", text: ts ? ts.label : e.type })),
        el("dt", { text: "Aliase" }), el("dd", {}, aliases.length ? el("div", { class: "chips" }, aliases.map((a) => el("span", { class: "chip", text: String(a) }))) : "-")),
      el("button", { type: "button", class: "btn small", text: "Weiterrecherchieren",
        title: "Öffnet „Neue Recherche“ mit vorbereiteter Frage, startet nichts", onclick: () => followUp(e) }),
      el("div", { class: "sec-title", text: "Kanten (" + rels.length + ")" }));
    if (!rels.length) box.append(el("p", { class: "muted", text: "Keine Kanten." }));
    for (const r of rels) {
      box.append(el("button", { type: "button", class: "edge-link", onclick: () => selectEdge(r.id, true) },
        r.subject_name + " → " + predLabel(r.predicate) + " → " + r.object_name,
        el("span", { class: "st", text: (STATUS[r.status] || { label: r.status }).label })));
    }
  }

  function followUp(e) {
    closeDrawers();
    openModal("Welche Beziehungen hat " + e.name + " zu Unternehmen, Marken, Produkten oder Technologien?");
  }

  async function getChunk(id) {
    if (S.chunks.has(id)) return S.chunks.get(id);
    const c = await api("/api/chunks/" + id);
    S.chunks.set(id, c);
    return c;
  }
  async function showChunk(chunkId) {
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    box.append(el("h2", { text: "Abschnitt A" + chunkId }), el("p", { class: "muted", text: "Lädt…" }));
    try {
      const c = await getChunk(chunkId);
      clear(box);
      box.append(el("h2", { text: "Abschnitt A" + c.id }),
        el("div", { class: "src", style: "margin-top:8px" }, el("b", { text: domainOf(c.source_url) || "Quelle" }), " ", el("span", { class: "muted", text: c.source_title || "(ohne Titel)" })),
        c.source_url && /^https?:\/\//i.test(c.source_url)
          ? el("div", { class: "link-line" }, el("a", { href: c.source_url, target: "_blank", rel: "noopener noreferrer", text: "Quelle öffnen ↗" })) : null,
        el("blockquote", { class: "chunk-text", text: c.text }));
    } catch (e) { clear(box); box.append(el("p", { class: "err", text: "Abschnitt nicht ladbar: " + e.message })); }
  }

  // ---- Fragen ----
  function refChip(id) {
    const num = parseInt(id.slice(1), 10), isK = id.startsWith("K");
    const b = el("button", { type: "button", class: "ref", "data-ref": id, text: (isK ? "Kante " : "Abschnitt ") + num,
      title: isK ? "Kante öffnen" : "Abschnitt öffnen", onclick: () => (isK ? selectEdge(num, true) : showChunk(num)) });
    if (isK) {
      const r = relById(num);
      if (r) {
        const q = r.evidences && r.evidences[0] ? " – „" + cut(r.evidences[0].quote, 110) + "“" : "";
        b.title = r.subject_name + " → " + predLabel(r.predicate) + " → " + r.object_name + q;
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
  function renderAnswerText(text) {
    const box = el("div", { class: "atext" });
    let list = null, section = null;
    const target = () => section || box;
    for (const raw of String(text || "").split(/\r?\n/)) {
      const line = raw.trimEnd();
      const hm = HEAD_RE.exec(line);
      if (hm) {
        list = null;
        const key = hm[1].toLowerCase().replace(" ", "-");
        const lab = hm[1][0].toUpperCase() + hm[1].slice(1).toLowerCase();
        section = el("div", { class: "asec " + key });
        if (key === "nicht-belegt") section.append(el("span", { class: "asec-ico", text: "i", "aria-hidden": "true" }));
        const body = el("div", { class: "asec-body" }, el("div", { class: "asec-title", text: lab }));
        section.append(body);
        box.append(section);
        section = body;
        if (hm[2].trim()) { const p = el("p"); renderInline(hm[2], p); body.append(p); }
        continue;
      }
      const m = /^\s*[-*]\s+(.*)$/.exec(line);
      if (m) {
        if (!list) { list = el("ul"); target().append(list); }
        const li = el("li"); renderInline(m[1], li); list.append(li);
      } else {
        list = null;
        if (!line.trim()) continue;
        const p = el("p"); renderInline(line, p); target().append(p);
      }
    }
    return box;
  }
  function renewButton(question) {
    return el("div", { class: "renew" }, el("button", { type: "button", class: "btn renew-btn", text: "Dazu neu recherchieren",
      title: "Öffnet Neue Recherche mit dieser Frage, startet nichts automatisch.", onclick: () => { closeDrawers(); openModal(question); } }));
  }
  function renderScope() {
    const box = $("ask-scope"); clear(box);
    if (!S.data) return;
    const n = (S.data.sources || []).filter((s) => s.ok).length;
    box.append("Durchsucht nur die " + n + " geladenen Quellen dieser Untersuchung. Für neue Quellen: ",
      el("a", { href: "#", class: "scope-link", text: "Neue Recherche", onclick: (ev) => { ev.preventDefault(); closeDrawers(); openModal($("aq").value.trim()); } }), ".");
  }
  function answerCard(q, opts) {
    opts = opts || {};
    const ids = q.context_ids || [];
    const mode = MODE_LABEL[q.mode] || "RAG";
    return el("div", { class: "answer" },
      opts.head ? el("div", { class: "answer-head", text: mode }) : null,
      el("div", { class: "answer-body" }, opts.question ? el("div", { class: "qline", text: q.question }) : null, renderAnswerText(q.answer)),
      el("div", { class: "info", text: [mode, ids.length + " Kontexte", (q.tokens_in || 0) + " / " + (q.tokens_out || 0) + " Tokens", cents(q.cost_usd),
        (q.latency_s !== null && q.latency_s !== undefined ? Number(q.latency_s).toFixed(1) : "-") + " s"].join(" · ") }));
  }
  function renderHistory() {
    const h = $("history"); clear(h);
    const qs = ((S.data && S.data.questions) || []).filter((q) => !S.latest.includes(q));
    if (!qs.length) return;
    const wasOpen = h.dataset.open === "1";
    const d = el("details", { class: "hist", ontoggle: () => { h.dataset.open = d.open ? "1" : "0"; } }, el("summary", { text: "Frühere Fragen (" + qs.length + ")" }));
    if (wasOpen) d.open = true;
    for (const q of qs.slice().reverse()) {
      d.append(el("details", { class: "hist-item" },
        el("summary", {}, el("span", { class: "hq", text: q.question }), el("span", { class: "chip", text: MODE_LABEL[q.mode] || "RAG" })),
        answerCard(q, {}), hasGap(q.answer) ? renewButton(q.question) : null));
    }
    h.append(d);
  }
  function skeleton(label) {
    return el("div", { class: "skel", "aria-hidden": "true" }, label ? el("div", { class: "small-text muted", text: label }) : null, el("i"), el("i"), el("i"));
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
    S.latest = []; renderHistory();
    const slots = modes.map((m) => { const s = skeleton(modes.length > 1 ? MODE_LABEL[m] : ""); out.append(s); return s; });
    try {
      for (let i = 0; i < modes.length; i++) {
        const m = modes[i];
        if (S.id !== invId) break;
        $("ask-status").textContent = "Frage läuft (" + MODE_LABEL[m] + ")…";
        try {
          const r = await post("/api/investigations/" + invId + "/ask", { question, mode: m });
          if (S.id !== invId) break;
          const rec = { question, mode: m, answer: r.answer, context_ids: r.context_ids, tokens_in: r.tokens_in,
            tokens_out: r.tokens_out, cost_usd: r.cost_usd, latency_s: r.latency_s };
          data.questions.push(rec); S.latest.push(rec);
          slots[i].replaceWith(answerCard(rec, { head: modes.length > 1 }));
          if (hasGap(rec.answer) && !out.querySelector(".renew")) out.append(renewButton(question));
        } catch (e) {
          if (S.id !== invId) break;
          slots[i].replaceWith(el("div", { class: "answer err", text: MODE_LABEL[m] + ": " + e.message }));
        }
      }
      if (S.id === invId) { $("ask-status").textContent = ""; renderHistory(); }
      loadList();
    } finally {
      S.busyAsk = false; $("ask-btn").disabled = false; $("ask-btn").classList.remove("loading");
    }
  }
  function setMode(mode) {
    S.mode = mode;
    for (const x of document.querySelectorAll(".seg-btn")) x.classList.toggle("active", x.dataset.mode === mode);
    $("mode-hint").textContent = MODE_HINT[mode];
  }

  // ---- Export / Import ----
  function doExport() {
    if (S.id === null) return;
    const a = el("a", { href: "/api/investigations/" + S.id + "/export", download: "recherche-" + S.id + ".json" });
    document.body.append(a); a.click(); a.remove();
  }
  async function doImport(file) {
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      const r = await post("/api/import", data);
      await loadList(); openInvestigation(r.id);
    } catch (e) { toast("Import fehlgeschlagen: " + e.message); }
    $("import-file").value = "";
  }

  // ---- Start ----
  function init() {
    $("new-form").addEventListener("submit", startNew);
    $("new-btn").addEventListener("click", () => { closeDrawers(); openModal(); });
    $("modal-close").addEventListener("click", closeModal);
    $("modal-cancel").addEventListener("click", closeModal);
    $("modal").addEventListener("mousedown", (ev) => { if (ev.target === $("modal")) closeModal(); });
    for (const q of EXAMPLES) {
      $("examples").append(el("button", { type: "button", class: "chip", text: q, onclick: () => { $("nq").value = q; $("nq").focus(); } }));
    }
    $("nn").addEventListener("input", () => { $("nn-out").textContent = $("nn").value; });
    $("import-btn").addEventListener("click", () => $("import-file").click());
    $("import-file").addEventListener("change", (ev) => doImport(ev.target.files[0]));
    $("export-btn").addEventListener("click", doExport);
    $("filter-btn").addEventListener("click", () => {
      const open = $("filter-pop").hidden;
      $("filter-pop").hidden = !open; $("filter-btn").setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("mousedown", (ev) => { if (!$("filter-pop").hidden && !$("filter-wrap").contains(ev.target)) closeFilter(); });
    document.addEventListener("keydown", (ev) => {
      if (ev.key !== "Escape") return;
      if (!$("modal").hidden) closeModal(); else if (!$("filter-pop").hidden) closeFilter(); else closeDrawers();
    });
    for (const t of document.querySelectorAll(".tab")) t.addEventListener("click", () => switchTab(t.dataset.tab));
    for (const b of document.querySelectorAll(".seg-btn")) b.addEventListener("click", () => setMode(b.dataset.mode));
    setMode("rag");
    $("ask-form").addEventListener("submit", (ev) => { ev.preventDefault(); doAsk(S.mode === "both" ? ["rag", "graph"] : [S.mode]); });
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
    $("legend-box").open = false; // eingeklappt, damit die Karte frei bleibt
    resetBeleg();
    window.addEventListener("resize", () => { if (S.cy) S.cy.resize(); });
    loadList();
    // Direktlink: /#5 öffnet Untersuchung 5 (für Demo und Screenshots)
    const fromHash = () => { const n = parseInt(location.hash.slice(1), 10); if (n > 0) openInvestigation(n); };
    window.addEventListener("hashchange", fromHash);
    fromHash();
  }
  init();
})();
