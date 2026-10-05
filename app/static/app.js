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
    hidden: { type: new Set(), pred: new Set(), status: new Set() }, hideRej: false, hideIso: true,
    focus: null, extending: null, mm: "new", flow: null, deg: new Map(), extIds: new Set(), pulseT: null };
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
  function toast(msg, kind) {
    const t = $("toast");
    t.className = "toast" + (kind === "ok" ? " ok" : "");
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
  const canExtend = () => !!(S.data && S.data.investigation.status === "fertig" && !S.extending);
  function setModalMode(mode) {
    S.mm = mode === "extend" && canExtend() ? "extend" : "new";
    for (const b of document.querySelectorAll("#modal-mode .seg-btn")) b.classList.toggle("active", b.dataset.mm === S.mm);
    $("modal-title").textContent = S.mm === "extend" ? "Zur Karte hinzufügen" : "Neue Recherche";
    $("start-btn").textContent = S.mm === "extend" ? "Zur Karte hinzufügen" : "Recherche starten";
    $("extend-note").hidden = S.mm !== "extend";
  }
  function openModal(prefill, opts) {
    $("new-error").hidden = true;
    if (typeof prefill === "string") $("nq").value = prefill;
    $("modal-mode").hidden = !canExtend();
    setModalMode(opts && opts.extend ? "extend" : "new");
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
      if (S.mm === "extend" && canExtend()) {
        const id = S.id;
        await post("/api/investigations/" + id + "/extend", { question, n_sources: isNaN(n) ? 10 : n, urls });
        closeModal();
        beginExtend(id);
        return;
      }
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
  function showProgress(status, text, opt) {
    const p = $("progress");
    const ext = !!(opt && opt.extend);
    p.hidden = false; clear(p);
    p.classList.toggle("extend", ext);
    const failed = status === "fehler";
    const stage = status === "fertig" ? STEPS.length : stageOf(text);
    const card = el("div", { class: "progress-card" + (failed ? " error" : "") },
      el("h3", { text: ext ? (failed ? "Erweiterung fehlgeschlagen" : "Karte wird erweitert") : failed ? "Recherche fehlgeschlagen" : status === "fertig" ? "Recherche abgeschlossen" : "Recherche läuft" }),
      el("div", { class: "muted small-text", text: failed ? (ext ? "Die Karte blieb unverändert." : "Die Pipeline wurde abgebrochen.") : ext ? "Die Karte bleibt sichtbar. Neue Knoten werden danach markiert." : "Das dauert meist ein bis zwei Minuten." }),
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

  // ---- Karte erweitern ----
  function capturePositions() {
    const pos = {};
    if (S.cy) S.cy.nodes().forEach((n) => { pos[n.id().slice(1)] = { x: n.position().x, y: n.position().y }; });
    return pos;
  }
  function beginExtend(id) {
    S.extending = { id, ents: new Set(S.data.entities.map((e) => e.id)), rels: new Set(S.data.relations.map((r) => r.id)), pos: capturePositions(),
      vp: S.cy ? { zoom: S.cy.zoom(), pan: Object.assign({}, S.cy.pan()) } : null };
    showProgress("laeuft", "Gestartet", { extend: true });
    pollExtend(id);
    loadList();
  }
  function pollExtend(id) {
    clearInterval(S.poll);
    $("start-btn").disabled = true;
    const deadline = Date.now() + 10 * 60 * 1000;
    const tick = async () => {
      if (Date.now() > deadline) {
        clearInterval(S.poll); S.extending = null; $("start-btn").disabled = false;
        showProgress("fehler", "Zeitüberschreitung im Browser (10 Minuten). Prüfe die Liste, ob die Erweiterung noch läuft.", { extend: true });
        return;
      }
      try {
        const s = await api("/api/investigations/" + id + "/status");
        if (s.status === "laeuft") showProgress("laeuft", s.step || "", { extend: true });
        else { clearInterval(S.poll); $("start-btn").disabled = false; finishExtend(id, s); }
      } catch (e) { showProgress("laeuft", "Status nicht abrufbar (" + e.message + ")", { extend: true }); }
    };
    S.poll = setInterval(tick, 1500);
    tick();
  }
  async function finishExtend(id, s) {
    const ext = S.extending; S.extending = null;
    loadList();
    if (!ext || S.id !== id) { toast("Erweiterung von Untersuchung " + id + " ist abgeschlossen.", "ok"); return; }
    if (s.last_extend_error || s.status === "fehler") {
      showProgress("fehler", s.last_extend_error || s.error || "unbekannt", { extend: true });
      return;
    }
    try {
      const data = await api("/api/investigations/" + id);
      if (S.id !== id) return;
      S.data = data;
      $("progress").hidden = true;
      renderHead(); renderFilters(); renderMap({ prev: ext }); renderHistory(); renderScope(); resetBeleg();
      const nE = data.entities.filter((e) => !ext.ents.has(e.id)).length, nR = data.relations.filter((r) => !ext.rels.has(r.id)).length;
      toast("+" + nE + " Knoten, +" + nR + " Kanten hinzugefügt", "ok");
    } catch (e) { toast("Laden fehlgeschlagen: " + e.message); }
  }

  // ---- Untersuchung laden und Karte ----
  function placeholder(icon, title, text) {
    return el("div", { class: "placeholder" }, svgIcon(icon, 40), el("strong", { text: title }), el("span", { class: "small-text", text }));
  }
  function resetBeleg() {
    const box = $("beleg"); clear(box);
    const actors = S.data ? centralActors() : [];
    if (!actors.length) {
      box.append(placeholder(["M10 36 24 12l14 24", "M16 28h16"], "Nichts ausgewählt", "Klicke auf eine Kante oder einen Knoten der Karte, um die Belege zu sehen."));
      return;
    }
    box.append(el("div", { class: "sec-title", style: "margin-top:0", text: "Zentrale Akteure" }),
      el("p", { class: "muted small-text", style: "margin-bottom:8px", text: "Firmen, über die die meisten Wege zwischen anderen Firmen laufen. Klicke auf eine Kante oder einen Knoten für Belege." }));
    for (const a of actors) {
      const ts = TYPE_STYLE[a.type] || { color: "#6b7280", shape: "ellipse" };
      box.append(el("button", { type: "button", class: "actor", onclick: () => focusEntity(a.id) },
        el("i", { class: "dot", style: "background:" + ts.color + ";border-radius:" + (ts.shape === "ellipse" ? "50%" : "2px") }),
        el("span", { class: "nm", text: a.name }), el("span", { class: "ct", text: plural(a.deg, "Verbindung", "Verbindungen") })));
    }
    box.append(el("div", { class: "tipp" }, "Tipp: Zwei Firmen verbinden mit ",
      el("a", { href: "#", class: "scope-link", text: "Verbindung finden", onclick: (ev) => { ev.preventDefault(); openConnect(null); } }), "."));
  }
  function centralActors() {
    if (!S.cy) return [];
    const nodes = S.cy.nodes().not(".fhide");
    const edges = S.cy.edges('[status != "unbelegt"]').not(".fhide").not(".rejected");
    if (edges.empty()) return [];
    const els = nodes.union(edges);
    const bc = els.betweennessCentrality({ directed: false });
    return nodes.map((n) => ({ n, b: bc.betweenness(n) })).filter((x) => x.b > 0).sort((x, y) => y.b - x.b).slice(0, 6)
      .map((x) => ({ id: Number(x.n.id().slice(1)), name: x.n.data("name"), type: x.n.data("type"), deg: S.deg.get(Number(x.n.id().slice(1))) || 0 }));
  }
  function backBtn() {
    return el("button", { type: "button", class: "btn ghost small back-link", text: "← Übersicht", onclick: () => { clearFocus(false); if (S.cy) S.cy.elements().unselect(); resetBeleg(); } });
  }
  async function openInvestigation(id) {
    try {
      const data = await api("/api/investigations/" + id);
      S.id = id; S.data = data; S.latest = []; S.extending = null; $("connect-bar").hidden = true;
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
    document.title = "Recherchekarte · " + cut(inv.question, 60);
    $("head-sub").textContent = [fmtDate(inv.created_at, false), "Untersuchung " + inv.id].join(" · ") + (inv.prompt_version ? " · Prompt " + inv.prompt_version : "");
    $("filter-wrap").hidden = false; $("export-wrap").hidden = false; $("connect-btn").hidden = false;
    const xe = $("extend-err");
    xe.hidden = !inv.last_extend_error;
    xe.textContent = inv.last_extend_error ? "Letzte Erweiterung fehlgeschlagen: " + inv.last_extend_error : "";
    renderSteps();
    $("search-box").hidden = false; $("legend-box").hidden = false; $("zoom-box").hidden = false;
    const m = $("metrics"); clear(m); m.hidden = false;
    const okSrc = st.n_sources_ok !== undefined ? st.n_sources_ok : sources.filter((s) => s.ok).length;
    const total = relations.length;
    const pct = (n) => (total ? Math.round((n / total) * 100) + " %" : "");
    const nConf = (S.data.conflicts || []).length;
    const share = st.largest_component_share !== null && st.largest_component_share !== undefined ? st.largest_component_share : linkedShare();
    const gate = st.gate_quote === null || st.gate_quote === undefined ? "" : "Gate-Quote " + Math.round(st.gate_quote * 100) + " %";
    m.append(
      tile("Kanten", total),
      tile("Belegt", c.belegt, "ok", pct(c.belegt), gate || "Zitat wörtlich in der Quelle"),
      tile("Unscharf", c.belegt_unscharf, "", pct(c.belegt_unscharf)),
      tile("Quellen", okSrc + "/" + sources.length, "", "", "Quellen erfolgreich geladen"),
      tile("Vernetzung", share === null ? "-" : Math.round(share * 100) + " %", "", "",
        "Anteil der Firmen im größten zusammenhängenden Netz" + (st.n_components ? " (" + plural(st.n_components, "Netz", "Netze") + ", " + st.n_entities + " Knoten)" : "")),
      tile("Kosten", cents(inv.cost_usd), "", "", "Laufzeit " + (inv.runtime_s !== null && inv.runtime_s !== undefined ? Math.round(inv.runtime_s) + " s" : "-")
        + (inv.prompt_version ? " · Prompt " + inv.prompt_version : "")),
      ...(nConf ? [tile("Widersprüche", nConf, "warn", "", "Mögliche Widersprüche zwischen Kanten")] : []));
    const lg = $("legend"); clear(lg);
    for (const t of Object.values(TYPE_STYLE)) {
      lg.append(el("span", {}, el("i", { class: "dot", style: "background:" + t.color + ";border-radius:" + (t.shape === "ellipse" ? "50%" : "2px") }), t.label));
    }
    for (const k of ["belegt", "belegt_unscharf", "unbelegt"]) {
      const s = STATUS[k];
      lg.append(el("span", {}, el("i", { class: "line", style: "border-top-color:" + s.edge + ";border-top-style:" + (s.dashed ? "dashed" : "solid") }), s.label));
    }
    lg.append(el("span", {}, el("i", { class: "pathline" }), "Antwort / Pfad"));
    if ((S.data.steps || []).some((x) => x.kind === "extend")) lg.append(el("span", {}, el("i", { class: "new-ring" }), "neu hinzugefügt"));
    // Gegen Automation Bias: Qualitätsprobe 05.10. zeigte, dass ein gefundenes Zitat die Aussage nicht immer trägt
    lg.append(el("span", { class: "note", text: "„belegt“ heißt: Zitat steht wörtlich in der Quelle. Ob es die Beziehung trägt, bitte im Beleg prüfen." }));
    renderSources();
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
      style: "background:hsl(" + h + ",70%,93%);color:hsl(" + h + ",55%,32%)" });
  }
  function focusSource(url, dom) {
    if (S.focus && S.focus.sourceUrl === url) { clearFocus(false); return; }
    const rels = new Set();
    for (const r of S.data.relations) if ((r.evidences || []).some((ev) => ev.source_url === url)) rels.add(r.id);
    if (!rels.size) return;
    if (!setFocus({ rels, paths: [], sourceUrl: url, chipText: "Quelle: " + dom + " · " + plural(rels.size, "Kante", "Kanten") })) toast("Die Kanten dieser Quelle sind ausgeblendet. Prüfe die Filter.");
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
    for (const r of S.data.relations) for (const id of [r.subject_id, r.object_id]) if (!parent.has(id)) parent.set(id, id);
    if (!parent.size) return null;
    for (const r of S.data.relations) parent.set(find(r.subject_id), find(r.object_id));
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
  }
  function focusStep(s) {
    if (S.focus && S.focus.stepId === s.id) { clearFocus(false); return; }
    const mine = (sid) => (s.kind === "extend" ? sid === s.id : sid === null || sid === undefined || sid === s.id);
    const rels = new Set(S.data.relations.filter((r) => mine(r.step_id)).map((r) => r.id));
    const nodes = new Set(S.data.entities.filter((e) => mine(e.step_id)).map((e) => e.id));
    setFocus({ rels, nodes, paths: [], stepId: s.id,
      chipText: (s.kind === "extend" ? "Neu in diesem Schritt" : "Ausgangskarte") + " · " + plural(rels.size, "Kante", "Kanten") });
  }

  function renderMap(opts) {
    opts = opts || {};
    const prev = opts.prev || null;
    stopFlow(); S.focus = null; $("focus-chip").hidden = true;
    clearTimeout(S.pulseT);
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
    S.deg = deg;
    const extSteps = (S.data.steps || []).filter((x) => x.kind === "extend");
    S.extIds = new Set(extSteps.map((x) => x.id));
    const latest = extSteps.length ? Math.max(...extSteps.map((x) => x.id)) : null;
    const newCls = (sid) => (sid && S.extIds.has(sid) ? (sid === latest ? "newer" : "newold") : "");
    const els = [];
    // Die 12 am stärksten vernetzten Knoten zeigen ihren Namen immer, auch weit herausgezoomt (Beamer, 1366 px)
    const hubIds = new Set([...deg.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12).filter((x) => x[1] >= 3).map((x) => x[0]));
    for (const e of entities) {
      const cls = [newCls(e.step_id), hubIds.has(e.id) ? "hub" : ""].filter(Boolean).join(" ");
      const n = { data: { id: "e" + e.id, name: e.name, type: e.type, size: 26 + Math.min(deg.get(e.id) || 0, 12) * 3.2 }, classes: cls };
      if (prev && prev.pos[e.id]) n.position = { x: prev.pos[e.id].x, y: prev.pos[e.id].y };
      els.push(n);
    }
    for (const r of relations) {
      els.push({ data: { id: "k" + r.id, source: "e" + r.subject_id, target: "e" + r.object_id, status: r.status,
        label: edgeLabel(r) }, classes: (edgeClasses(r) + " " + newCls(r.step_id)).trim() });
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
        { selector: "node, edge", style: { "transition-property": "underlay-opacity, underlay-padding, opacity", "transition-duration": "300ms" } },
        { selector: "edge.confirmed", style: { width: 3.6 } },
        { selector: "edge.conflict", style: { "underlay-color": "#d92d20", "underlay-opacity": 0.3, "underlay-padding": 5, color: "#b42318" } },
        { selector: "edge.rejected", style: { opacity: 0.25 } },
        { selector: ".faded", style: { opacity: 0.12 } },
        { selector: "node.hub", style: { "min-zoomed-font-size": 0, "font-size": 15, "font-weight": 600, "text-outline-width": 4 } },
        { selector: "node.newer", style: { "border-color": "#d97706", "border-width": 4 } },
        { selector: "node.newold", style: { "border-color": "#f0b45a", "border-width": 3 } },
        { selector: "edge.newer", style: { "underlay-color": "#f59e0b", "underlay-opacity": 0.14, "underlay-padding": 2 } },
        { selector: ".pulse", style: { "underlay-color": "#f59e0b", "underlay-opacity": 0.75, "underlay-padding": 14 } },
        { selector: ".dim", style: { opacity: 0.07, "text-opacity": 0, "underlay-opacity": 0 } },
        { selector: "edge.fo", style: { opacity: 1, width: 3.4, "text-opacity": 1, "z-index": 20, "underlay-color": "#4f46e5", "underlay-opacity": 0.14, "underlay-padding": 5 } },
        { selector: "node.fn", style: { opacity: 1, "border-color": "#4f46e5", "border-width": 3.5, "z-index": 20 } },
        { selector: "edge.pe", style: { width: 5, "line-color": "#4f46e5", "target-arrow-color": "#4f46e5", "line-style": "dashed", "line-dash-pattern": [9, 5],
          "arrow-scale": 1.1, "z-index": 30, opacity: 1, "text-opacity": 1 } },
        { selector: ".pv", style: { "underlay-color": "#f59e0b", "underlay-opacity": 0.6, "underlay-padding": 9, "z-index": 40, opacity: 1 } },
        { selector: ".fhide", style: { display: "none" } },
        { selector: "node:selected, edge:selected", style: { "overlay-color": "#4f46e5", "overlay-opacity": 0.16, "overlay-padding": 6 } },
        { selector: ".hl", style: { opacity: 1 } },
        { selector: "edge.rejected.hl", style: { opacity: 0.5 } },
        { selector: "edge.hl, edge.hover, edge:selected", style: { "text-opacity": 1, "z-index": 10 } },
        { selector: "edge.hl", style: { width: 3 } },
        { selector: "edge.confirmed.hl", style: { width: 4.4 } },
      ],
      layout: { name: "preset" },
      zoom: prev && prev.vp ? prev.vp.zoom : 1, pan: prev && prev.vp ? prev.vp.pan : { x: 0, y: 0 },
    });
    window.__cy = S.cy; // Debug-Referenz für den E2E-Test
    // Hub-Namen wachsen beim Herauszoomen mit, damit sie lesbar bleiben (Bildschirmgröße ca. 11 px)
    const hubFont = () => { const z = S.cy.zoom(); S.cy.style().selector("node.hub").style("font-size", Math.max(13, Math.min(42, 11 / z))).update(); };
    S.cy.on("zoom", hubFont); hubFont();
    S.cy.on("mouseover", "edge", (ev) => ev.target.addClass("hover"));
    S.cy.on("mouseout", "edge", (ev) => ev.target.removeClass("hover"));
    S.cy.on("tap", "node", (ev) => { highlightNode(ev.target); showNode(ev.target.data("id").slice(1)); });
    S.cy.on("tap", "edge", (ev) => { selectEdge(parseInt(ev.target.id().slice(1), 10), false); });
    S.cy.on("tap", (ev) => { if (ev.target === S.cy) resetHighlight(); });
    applyFilters();
    S.cy.resize();
    // Layout nur über sichtbare Elemente, damit ausgeblendete Einzelknoten keinen Platz belegen
    if (prev && Object.keys(prev.pos).length) {
      const fresh = entities.filter((e) => !prev.pos[e.id]).map((e) => e.id);
      placeNewNodes(fresh, prev.pos);
      S.cy.resize();
      const vis = S.cy.elements().not(".fhide");
      if (vis.nonempty()) S.cy.animate({ fit: { eles: vis, padding: 36 }, duration: reduced() ? 0 : 600, easing: "ease-in-out-cubic" });
      const fe = S.cy.nodes().filter((n) => !prev.ents.has(Number(n.id().slice(1))))
        .union(S.cy.edges().filter((e) => !prev.rels.has(Number(e.id().slice(1)))));
      pulseNew(fe);
    } else {
      layoutComponents();
      fitView();
      setTimeout(fitView, 60);
    }
  }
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
    for (const c of document.querySelectorAll(".step-chip")) c.classList.toggle("on", !!S.focus && S.focus.stepId === Number(c.dataset.step));
    markSources();
  }
  function setFocus(spec) {
    if (!S.cy) return false;
    clearPreview();
    clearFocus(true);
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
    $("focus-text").textContent = spec.chipText || ((spec.title || "Antwort auf der Karte") + " · " + plural(edges.length, "Kante", "Kanten")
      + (S.focus.nPaths ? " · " + plural(S.focus.nPaths, "Pfad", "Pfade") : ""));
    $("focus-chip").hidden = false;
    markStepChips();
    // auf den Ausschnitt zoomen, aber nicht über Zoomstufe 1.5 hinaus
    const bb = keep.boundingBox({ includeLabels: false });
    const pad = 90, w = S.cy.width(), h = S.cy.height();
    const z = Math.max(S.cy.minZoom(), Math.min(1.3, w / (bb.w + 2 * pad), h / (bb.h + 2 * pad)));
    S.cy.animate({ zoom: z, center: { eles: keep } }, { duration: reduced() ? 0 : 550, easing: "ease-in-out-cubic" });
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
    const e = S.cy.getElementById("k" + relId);
    if (e.empty()) return;
    S.cy.elements().unselect(); e.select();
    S.cy.animate({ center: { eles: e.connectedNodes().union(e) } }, { duration: reduced() ? 0 : 250 });
  }
  function centerNode(entId) {
    if (!S.cy) return;
    const n = S.cy.getElementById("e" + entId);
    if (n.empty()) return;
    S.cy.elements().unselect(); n.select();
    S.cy.animate({ center: { eles: n } }, { duration: reduced() ? 0 : 250 });
  }

  // ---- Verbindung finden ----
  const entName = (id) => { const e = entityById(id); return e ? e.name : "?"; };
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
        setFocus({ rels: new Set(), nodes: new Set([a, b]), paths: [], src: "path", chipText: "Keine Verbindung zwischen " + entName(a) + " und " + entName(b) });
        msg.textContent = "Keine Verbindung gefunden";
        msg.classList.add("connect-msg-bad");
      }
    } catch (e) { msg.textContent = "Fehler: " + e.message; }
  }
  function renderPathPanel(a, b, paths) {
    switchTab("beleg"); openDrawer();
    const box = $("beleg"); clear(box);
    const A = entName(a), B = entName(b);
    box.append(backBtn(), el("h2", { class: "triple" }, A, el("span", { class: "arrow", text: "↔" }), B));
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
          el("div", { class: "foot" }, badge(r.status),
            el("button", { type: "button", class: "btn ghost small", text: "Beleg öffnen", onclick: (ev2) => { ev2.stopPropagation(); selectEdge(r.id, true); } }))));
        if (j < p.length - 1) box.append(el("div", { class: "path-conn", "aria-hidden": "true", text: "▼" }));
      });
    });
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
    $("tab-quellen").hidden = name !== "quellen";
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
      backBtn(),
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
      backBtn(),
      el("h2", { text: e.name }),
      el("dl", { class: "kv", style: "margin-top:12px" },
        el("dt", { text: "Typ" }), el("dd", {}, el("span", { class: "chip", style: ts ? "background:" + ts.color + "1f;color:" + ts.color : "", text: ts ? ts.label : e.type })),
        el("dt", { text: "Aliase" }), el("dd", {}, aliases.length ? el("div", { class: "chips" }, aliases.map((a) => el("span", { class: "chip", text: String(a) }))) : "-")),
      el("div", { class: "chips" },
        el("button", { type: "button", class: "btn small", text: "Weiterrecherchieren",
          title: "Öffnet „Zur Karte hinzufügen“ mit vorbereiteter Frage, startet nichts", onclick: () => followUp(e) }),
        el("button", { type: "button", class: "btn small", text: "Verbindung zu …", title: "Zeigt, wie " + e.name + " mit einer anderen Firma zusammenhängt",
          onclick: () => { closeDrawers(); openConnect(e.id); } })),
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
    openModal("Welche Beziehungen hat " + e.name + " zu Unternehmen, Marken, Produkten oder Technologien?", { extend: true });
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
        if (hm[2].trim()) { const p = el("p"); renderInline(hm[2], p); hoverRefs(p, hm[2]); body.append(p); }
        continue;
      }
      const m = /^\s*[-*]\s+(.*)$/.exec(line);
      if (m) {
        if (!list) { list = el("ul"); target().append(list); }
        const li = el("li"); renderInline(m[1], li); hoverRefs(li, m[1]); list.append(li);
      } else {
        list = null;
        if (!line.trim()) continue;
        const p = el("p"); renderInline(line, p); hoverRefs(p, line); target().append(p);
      }
    }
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
  function answerCard(q, opts) {
    opts = opts || {};
    const ids = q.context_ids || [];
    const mode = MODE_LABEL[q.mode] || "RAG";
    let showBtn = null;
    if (opts.head) {
      showBtn = el("button", { type: "button", class: "btn small show-map", "aria-pressed": "false", text: "Auf Karte zeigen",
        title: "Hebt die Belege dieser Antwort auf der Karte hervor", onclick: () => setAnswerFocus(q) });
      showBtn._rec = q;
    }
    return el("div", { class: "answer" },
      opts.head ? el("div", { class: "answer-head" }, mode, showBtn) : null,
      el("div", { class: "answer-body" }, opts.question ? el("div", { class: "qline", text: q.question }) : null, pathChains(q.paths), renderAnswerText(q.answer)),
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
      const item = el("details", { class: "hist-item", ontoggle: () => { if (item.open) focusAnswer(q); else if (S.focus && S.focus.src === q) clearFocus(false); } },
        el("summary", {}, el("span", { class: "hq", text: q.question }), el("span", { class: "chip", text: MODE_LABEL[q.mode] || "RAG" })),
        answerCard(q, {}), hasGap(q.answer) ? renewButton(q.question) : null);
      d.append(item);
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
            tokens_out: r.tokens_out, cost_usd: r.cost_usd, latency_s: r.latency_s, paths: r.paths || [] };
          data.questions.push(rec); S.latest.push(rec);
          slots[i].replaceWith(answerCard(rec, { head: modes.length > 1 }));
          if (modes.length === 1 || m === "graph") setAnswerFocus(rec);
          if (hasGap(rec.answer) && !out.querySelector(".renew")) out.append(renewButton(question));
        } catch (e) {
          if (S.id !== invId) break;
          slots[i].replaceWith(el("div", { class: "answer err", text: MODE_LABEL[m] + ": " + e.message }));
        }
      }
      if (S.id === invId) {
        $("ask-status").textContent = ""; renderHistory();
        if (modes.length > 1 && S.latest.length && !S.latest.some((x) => x.mode === "graph")) setAnswerFocus(S.latest[0]);
      }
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
  function closeExport() { $("export-pop").hidden = true; $("export-btn").setAttribute("aria-expanded", "false"); }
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
      try { res = await fetch("/api/investigations/" + id + "/report"); } catch (e) { throw new Error("Server nicht erreichbar"); }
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
    } catch (e) { toast("Bericht nicht möglich: " + e.message); }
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
  function openHelp() { $("help-modal").hidden = false; $("help-ok").focus(); }
  function closeHelp() {
    $("help-modal").hidden = true;
    try { localStorage.setItem(HELP_KEY, "1"); } catch (_) { /* privater Modus */ }
    $("help-btn").focus();
  }
  function renderEmptyStart() {
    const box = $("empty"); clear(box);
    box.classList.add("start");
    box.append(svgIcon(["M14 33 24 15l10 18", "M9 33a5 5 0 1 0 10 0a5 5 0 1 0-10 0", "M19 15a5 5 0 1 0 10 0a5 5 0 1 0-10 0", "M29 33a5 5 0 1 0 10 0a5 5 0 1 0-10 0"], 44),
      el("p", {}, el("strong", { text: "Welche Beziehungen willst du belegen?" })),
      el("p", { class: "lead", text: "Stelle eine Frage nach Firmen und ihren Verbindungen. Die Karte zeigt nur, was in den Quellen mit Zitat steht." }),
      el("button", { type: "button", id: "empty-new", class: "btn primary", text: "Neue Recherche", onclick: () => openModal() }),
      el("div", { class: "eg-label", text: "Oder starte mit einer Beispielfrage" }),
      el("div", { class: "chips", id: "empty-examples" }, EXAMPLES.map((q) => el("button", { type: "button", class: "chip", text: q, onclick: () => openModal(q) }))),
      el("p", { class: "small-text muted", style: "margin-top:12px", text: "Oder links eine Untersuchung öffnen." }));
    box.hidden = false;
  }
  function isTyping(t) { return !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable); }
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
    for (const b of document.querySelectorAll("#modal-mode .seg-btn")) b.addEventListener("click", () => setModalMode(b.dataset.mm));
    $("connect-btn").addEventListener("click", () => { if ($("connect-bar").hidden) openConnect(null); else $("connect-bar").hidden = true; });
    $("connect-close").addEventListener("click", () => { $("connect-bar").hidden = true; });
    $("connect-go").addEventListener("click", runConnect);
    wirePicker("c-from"); wirePicker("c-to");
    $("focus-clear").addEventListener("click", () => clearFocus(false));
    $("new-btn").addEventListener("click", () => { closeDrawers(); openModal(); });
    $("modal-mode").hidden = true;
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
      const overlay = !$("modal").hidden || !$("help-modal").hidden;
      if (ev.key !== "Escape") {
        if (isTyping(ev.target) || overlay) return;
        if (ev.key === "/" && S.data) { ev.preventDefault(); $("search").focus(); }
        else if (ev.key.toLowerCase() === "n") { ev.preventDefault(); closeDrawers(); openModal(); }
        return;
      }
      if (!$("help-modal").hidden) closeHelp();
      else if (!$("modal").hidden) closeModal(); else if (!$("filter-pop").hidden) closeFilter();
      else if (!$("export-pop").hidden) closeExport();
      else if (!$("connect-bar").hidden) $("connect-bar").hidden = true;
      else if (S.focus) clearFocus(false);
      else if (S.cy && S.cy.elements(":selected").nonempty()) { S.cy.elements().unselect(); resetHighlight(); resetBeleg(); }
      else closeDrawers();
    });
    for (const t of document.querySelectorAll(".tab")) t.addEventListener("click", () => {
      if (t.dataset.tab === "beleg" && t.classList.contains("active")) resetBeleg();
      switchTab(t.dataset.tab);
    });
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
