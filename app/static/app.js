"use strict";
(function () {
  // ---- Konstanten ----
  const TYPE_STYLE = {
    unternehmen: { color: "#0072B2", shape: "ellipse", label: "Unternehmen" },
    marke: { color: "#D55E00", shape: "diamond", label: "Marke" },
    produkt: { color: "#009E73", shape: "round-rectangle", label: "Produkt" },
    technologie: { color: "#CC79A7", shape: "hexagon", label: "Technologie" },
    organisation: { color: "#7A5BA6", shape: "octagon", label: "Organisation" },
    person_sonstiges: { color: "#8C8C8C", shape: "triangle", label: "Person / Sonstiges" },
  };
  const PRED = {
    gehoert_zu: "gehört zu", besitzt_beteiligung: "Beteiligung", liefert_an: "liefert an",
    kooperiert_mit: "kooperiert", nutzt_technologie: "nutzt", produziert: "produziert",
    konkurriert_mit: "konkurriert", sonstiges: "sonstiges",
  };
  const STATUS = {
    belegt: { label: "belegt", edge: "#2b2f36", dashed: false },
    belegt_unscharf: { label: "belegt (unscharf)", edge: "#d9a300", dashed: false },
    unbelegt: { label: "unbelegt", edge: "#9aa0a6", dashed: true },
  };

  // ---- Zustand ----
  const S = { id: null, data: null, cy: null, mode: "rag", poll: null, busyAsk: false,
    hidden: { type: new Set(), pred: new Set(), status: new Set() }, hideRej: false };
  const DECISION_LABEL = { bestaetigt: "bestätigt", verworfen: "verworfen" };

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

  // ---- Liste ----
  async function loadList() {
    try {
      const rows = await api("/api/investigations");
      const ul = $("inv-list");
      clear(ul);
      if (!rows.length) ul.append(el("li", { class: "muted", text: "Noch keine Untersuchungen." }));
      for (const r of rows) {
        const li = el("li", { class: r.id === S.id ? "active" : "", onclick: () => openInvestigation(r.id) },
          el("span", { class: "q", text: cut(r.question, 70) }),
          el("span", { class: "meta", text: [fmtDate(r.created_at), r.status === "fertig" ? r.n_relations + " Kanten" : r.status,
            cents(r.cost_usd)].join(" · ") }));
        ul.append(li);
      }
    } catch (e) { toast("Liste: " + e.message); }
    try {
      const c = await api("/api/costs");
      $("total-cost").textContent = "Gesamtkosten: " + (c.total_usd * 100).toFixed(2) + " ct (" + c.total_usd.toFixed(4) + " USD)";
    } catch (_) { /* nicht kritisch */ }
  }

  // ---- Neue Untersuchung ----
  async function startNew(ev) {
    ev.preventDefault();
    const question = $("nq").value.trim();
    if (!question) { toast("Bitte eine Frage eingeben."); return; }
    const n = parseInt($("nn").value, 10);
    const urls = $("nu").value.split("\n").map((x) => x.trim()).filter(Boolean);
    $("start-btn").disabled = true;
    try {
      const r = await post("/api/investigations", { question, n_sources: isNaN(n) ? 10 : n, urls });
      showProgress("laeuft", "Gestartet");
      pollStatus(r.id);
      loadList();
    } catch (e) {
      showProgress("fehler", e.message);
      $("start-btn").disabled = false;
    }
  }
  function showProgress(status, text) {
    const p = $("progress");
    p.hidden = false;
    p.className = "progress" + (status === "fehler" ? " error" : status === "fertig" ? " done" : "");
    p.textContent = (status === "laeuft" ? "Läuft: " : status === "fertig" ? "Fertig. " : "Fehler: ") + (text || "");
  }
  function pollStatus(id) {
    clearInterval(S.poll);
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
          clearInterval(S.poll); showProgress("fertig", "");
          $("start-btn").disabled = false;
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
  async function openInvestigation(id) {
    try {
      const data = await api("/api/investigations/" + id);
      S.id = id; S.data = data;
      S.hidden = { type: new Set(), pred: new Set(), status: new Set() }; S.hideRej = false;
      if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
      renderHead(); renderFilters(); renderMap(); renderHistory();
      clear($("answers")); $("ask-status").textContent = "";
      $("beleg").className = "muted";
      $("beleg").textContent = "Klicke auf eine Kante oder einen Knoten, um Belege zu sehen.";
      for (const li of $("inv-list").children) li.classList.remove("active");
      loadList();
    } catch (e) { toast("Laden fehlgeschlagen: " + e.message); }
  }

  function relCounts(rels) {
    const c = { belegt: 0, belegt_unscharf: 0, unbelegt: 0 };
    for (const r of rels) if (r.status in c) c[r.status]++;
    return c;
  }
  function metric(label, value) { return el("span", {}, label + " ", el("b", { text: String(value) })); }
  function conflictMetric() {
    const n = (S.data.conflicts || []).length;
    const s = metric("Widersprüche", n);
    if (n) s.classList.add("conflict-count");
    return s;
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
    f.append(el("span", { class: "grp" }, el("b", { text: "Knoten:" }),
      types.map((t) => checkbox("type", t, (TYPE_STYLE[t] || { label: t }).label))));
    f.append(el("span", { class: "grp" }, el("b", { text: "Beziehung:" }),
      preds.map((p) => checkbox("pred", p, predLabel(p)))));
    f.append(el("span", { class: "grp" }, el("b", { text: "Status:" }),
      ["belegt", "belegt_unscharf", "unbelegt"].map((k) => checkbox("status", k, STATUS[k].label))));
    const rej = el("input", { type: "checkbox" });
    rej.addEventListener("change", () => { S.hideRej = rej.checked; applyFilters(); });
    f.append(el("label", {}, rej, "verworfene ausblenden"));
    // Knoten ohne sichtbare Kante standardmäßig aus, sonst stehen viele Einzelknoten aus Randquellen herum
    const iso = el("input", { type: "checkbox" });
    iso.checked = S.hideIso !== false;
    iso.addEventListener("change", () => { S.hideIso = iso.checked; applyFilters(true); });
    f.append(el("label", {}, iso, "Knoten ohne Kante ausblenden"));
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
      if (S.hideIso !== false) {
        S.cy.nodes().forEach((n) => {
          if (!n.hasClass("fhide") && n.connectedEdges().filter((e) => !e.hasClass("fhide")).empty()) n.addClass("fhide");
        });
      }
    });
    if (fit) S.cy.fit(S.cy.elements().not(".fhide"), 30);
  }

  function renderHead() {
    const { investigation: inv, relations, sources } = S.data;
    const st = inv.stats || {};
    const c = relCounts(relations);
    $("head").hidden = false;
    $("head-q").textContent = inv.question;
    const m = $("metrics"); clear(m);
    const okSrc = st.n_sources_ok !== undefined ? st.n_sources_ok : sources.filter((s) => s.ok).length;
    m.append(
      metric("Quellen ok", okSrc + "/" + sources.length), metric("Kanten", relations.length), conflictMetric(),
      metric("belegt", c.belegt), metric("unscharf", c.belegt_unscharf), metric("unbelegt", c.unbelegt),
      metric("Gate-Quote", st.gate_quote === null || st.gate_quote === undefined ? "-" : Math.round(st.gate_quote * 100) + " %"),
      metric("Kosten", cents(inv.cost_usd)),
      metric("Laufzeit", inv.runtime_s !== null && inv.runtime_s !== undefined ? Math.round(inv.runtime_s) + " s" : "-"),
      metric("Prompt", inv.prompt_version || "-"));
    const lg = $("legend"); clear(lg);
    for (const [k, t] of Object.entries(TYPE_STYLE)) {
      lg.append(el("span", {}, el("i", { class: "dot", style: "background:" + t.color + ";border-radius:" + (t.shape === "ellipse" ? "50%" : "2px") }), t.label));
    }
    for (const k of ["belegt", "belegt_unscharf", "unbelegt"]) {
      const s = STATUS[k];
      lg.append(el("span", {}, el("i", { class: "line", style: "border-top-color:" + s.edge + ";border-top-style:" + (s.dashed ? "dashed" : "solid") }), s.label));
    }
    // Gegen Automation Bias: Qualitätsprobe 05.10. zeigte, dass ein gefundenes Zitat die Aussage nicht immer trägt
    lg.append(el("span", { class: "muted", text: "„belegt“ heißt: Zitat steht wörtlich in der Quelle. Ob es die Beziehung trägt, bitte im Beleg prüfen." }));
  }

  function renderMap() {
    const { entities, relations } = S.data;
    $("empty").hidden = entities.length > 0;
    if (S.cy) { S.cy.destroy(); S.cy = null; }
    if (!entities.length) { $("empty").textContent = "Diese Untersuchung hat keine Entitäten."; $("empty").hidden = false; return; }
    const els = [];
    for (const e of entities) els.push({ data: { id: "e" + e.id, name: e.name, type: e.type } });
    for (const r of relations) {
      els.push({ data: { id: "k" + r.id, source: "e" + r.subject_id, target: "e" + r.object_id, status: r.status,
        label: edgeLabel(r) }, classes: edgeClasses(r) });
    }
    const nodeStyles = Object.entries(TYPE_STYLE).map(([t, s]) => ({
      selector: 'node[type = "' + t + '"]', style: { "background-color": s.color, shape: s.shape } }));
    S.cy = cytoscape({
      container: $("cy"), elements: els, wheelSensitivity: 0.3, minZoom: 0.2, maxZoom: 3,
      style: [
        { selector: "node", style: { label: "data(name)", "font-size": 11, color: "#1f2933", "text-valign": "bottom", "text-margin-y": 4, "min-zoomed-font-size": 7,
          "text-wrap": "wrap", "text-max-width": 110, width: 26, height: 26, "background-color": "#8C8C8C",
          "border-width": 1, "border-color": "#ffffff", "text-background-color": "#ffffff", "text-background-opacity": 0.75, "text-background-padding": 1 } },
        ...nodeStyles,
        { selector: "edge", style: { width: 2, "curve-style": "bezier", "target-arrow-shape": "triangle", "arrow-scale": 1,
          label: "data(label)", "font-size": 9, color: "#4b5563", "text-rotation": "autorotate", "text-background-color": "#ffffff",
          "text-background-opacity": 0.9, "text-background-padding": 2, "text-opacity": 0, "min-zoomed-font-size": 7, "line-color": STATUS.belegt.edge, "target-arrow-color": STATUS.belegt.edge } },
        { selector: 'edge[status = "belegt_unscharf"]', style: { "line-color": STATUS.belegt_unscharf.edge, "target-arrow-color": STATUS.belegt_unscharf.edge } },
        { selector: 'edge[status = "unbelegt"]', style: { "line-style": "dashed", "line-color": STATUS.unbelegt.edge, "target-arrow-color": STATUS.unbelegt.edge } },
        { selector: "edge.confirmed", style: { width: 4 } },
        { selector: "edge.conflict", style: { "underlay-color": "#d92d20", "underlay-opacity": 0.35, "underlay-padding": 5, color: "#b42318" } },
        { selector: "edge.rejected", style: { opacity: 0.25 } },
        { selector: ".faded", style: { opacity: 0.15 } },
        { selector: ".fhide", style: { display: "none" } },
        { selector: "node:selected, edge:selected", style: { "overlay-color": "#0b5cad", "overlay-opacity": 0.15, "overlay-padding": 6 } },
        { selector: ".hl", style: { opacity: 1 } },
        { selector: "edge.rejected.hl", style: { opacity: 0.5 } },
        { selector: "edge.hl, edge.hover, edge:selected", style: { "text-opacity": 1, "z-index": 10 } },
        { selector: "edge.hl", style: { width: 3.5 } },
        { selector: "edge.confirmed.hl", style: { width: 5 } },
      ],
      layout: { name: "cose", animate: false, nodeRepulsion: () => 22000, idealEdgeLength: () => 140, edgeElasticity: () => 80,
        nodeOverlap: 20, gravity: 0.4, numIter: 1500, padding: 30, randomize: true },
    });
    window.__cy = S.cy; // Debug-Referenz für den E2E-Test
    S.cy.on("mouseover", "edge", (ev) => ev.target.addClass("hover"));
    S.cy.on("mouseout", "edge", (ev) => ev.target.removeClass("hover"));
    S.cy.on("tap", "node", (ev) => { highlightNode(ev.target); showNode(ev.target.data("id").slice(1)); });
    S.cy.on("tap", "edge", (ev) => { selectEdge(parseInt(ev.target.id().slice(1), 10), false); });
    S.cy.on("tap", (ev) => { if (ev.target === S.cy) resetHighlight(); });
    applyFilters();
    setTimeout(() => { if (S.cy) { S.cy.resize(); S.cy.fit(S.cy.elements().not(".fhide"), 30); } }, 50);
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
    switchTab("beleg");
    const box = $("beleg"); clear(box); box.className = "";
    box.append(
      el("h2", { text: r.subject_name + " → " + predLabel(r.predicate) + " → " + r.object_name }),
      el("dl", { class: "kv" },
        el("dt", { text: "Kante" }), el("dd", { text: "K" + r.id }),
        el("dt", { text: "Subjekt" }), el("dd", { text: r.subject_name }),
        el("dt", { text: "Prädikat" }), el("dd", { text: predLabel(r.predicate) }),
        el("dt", { text: "Objekt" }), el("dd", { text: r.object_name }),
        el("dt", { text: "Status" }), el("dd", {}, badge(r.status)),
        el("dt", { text: "Zeitbezug" }), el("dd", { text: r.zeitbezug || "-" }),
        el("dt", { text: "Prüfung" }), el("dd", {}, r.user_decision === "verworfen"
          ? el("span", { class: "tag-rej", text: "verworfen" }) : (DECISION_LABEL[r.user_decision] || "offen"))),
      el("div", { class: "dec-row" },
        el("button", { type: "button", class: r.user_decision === "bestaetigt" ? "dec-on" : "", text: "Bestätigen",
          onclick: () => decide(r.id, "bestaetigt") }),
        el("button", { type: "button", class: r.user_decision === "verworfen" ? "dec-on" : "", text: "Verwerfen",
          onclick: () => decide(r.id, "verworfen") }),
        el("button", { type: "button", text: "Zurücksetzen", disabled: !r.user_decision, onclick: () => decide(r.id, null) })));
    for (const c of conflictsOf(r.id)) {
      box.append(el("div", { class: "warn-box" }, "Möglicher Widerspruch mit ",
        el("button", { type: "button", class: "ref", title: "Kante öffnen", text: "K" + c.other,
          onclick: () => selectEdge(c.other, true) }), ": " + c.grund));
    }
    box.append(el("h3", { text: "Belege (" + r.evidences.length + ")" }));
    if (!r.evidences.length) box.append(el("p", { class: "muted", text: "Keine Evidenz gespeichert." }));
    for (const ev of r.evidences) {
      box.append(el("div", { class: "ev" },
        el("blockquote", { text: ev.quote }),
        el("div", {}, "Gate: ", badge(ev.gate_status)),
        el("div", { text: ev.source_title || "(ohne Titel)" }),
        ev.source_url && /^https?:\/\//i.test(ev.source_url)
          ? el("a", { href: ev.source_url, target: "_blank", rel: "noopener noreferrer", text: ev.source_url }) : null,
        el("div", { class: "muted small-text", text: "Abgerufen: " + fmtDate(ev.source_fetched_at) + " · Abschnitt A" + ev.chunk_id })));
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
    switchTab("beleg");
    const box = $("beleg"); clear(box); box.className = "";
    const ts = TYPE_STYLE[e.type];
    const rels = S.data.relations.filter((r) => r.subject_id === e.id || r.object_id === e.id);
    box.append(
      el("h2", { text: e.name }),
      el("dl", { class: "kv" },
        el("dt", { text: "Typ" }), el("dd", { text: ts ? ts.label : e.type }),
        el("dt", { text: "Aliase" }), el("dd", { text: (e.aliases || []).join(", ") || "-" })),
      el("h3", { text: "Kanten (" + rels.length + ")" }));
    box.insertBefore(el("button", { type: "button", class: "small", text: "Weiterrecherchieren",
      title: "Füllt das Formular Neue Untersuchung vor, startet nichts", onclick: () => followUp(e) }), box.children[1]);
    if (!rels.length) box.append(el("p", { class: "muted", text: "Keine Kanten." }));
    for (const r of rels) {
      box.append(el("button", { type: "button", class: "edge-link", onclick: () => selectEdge(r.id, true) },
        r.subject_name + " → " + predLabel(r.predicate) + " → " + r.object_name + "  (" + (STATUS[r.status] || { label: r.status }).label + ")"));
    }
  }

  function followUp(e) {
    const q = $("nq");
    q.value = "Welche Beziehungen hat " + e.name + " zu Unternehmen, Marken, Produkten oder Technologien?";
    q.scrollIntoView({ behavior: "smooth", block: "center" });
    q.focus();
  }

  async function showChunk(chunkId) {
    switchTab("beleg");
    const box = $("beleg"); clear(box); box.className = "";
    box.append(el("h2", { text: "Abschnitt A" + chunkId }), el("p", { class: "muted", text: "Lädt…" }));
    try {
      const c = await api("/api/chunks/" + chunkId);
      clear(box);
      box.append(el("h2", { text: "Abschnitt A" + c.id }),
        el("div", { text: c.source_title || "(ohne Titel)" }),
        c.source_url && /^https?:\/\//i.test(c.source_url)
          ? el("a", { href: c.source_url, target: "_blank", rel: "noopener noreferrer", text: c.source_url }) : null,
        el("blockquote", { class: "chunk-text", text: c.text }));
    } catch (e) { clear(box); box.append(el("p", { class: "err", text: "Abschnitt nicht ladbar: " + e.message })); }
  }

  // ---- Fragen ----
  function renderInline(text, parent) {
    const parts = text.split(/(\*\*[^*]+\*\*|\[[KA]\d+(?:\s*[,;]\s*[KA]\d+)*\])/);
    for (const p of parts) {
      if (!p) continue;
      if (p.startsWith("**") && p.endsWith("**") && p.length > 4) parent.append(el("strong", { text: p.slice(2, -2) }));
      else if (/^\[[KA]\d+/.test(p)) {
        for (const id of p.slice(1, -1).split(/[,;]/).map((x) => x.trim())) {
          const num = parseInt(id.slice(1), 10);
          parent.append(el("button", { type: "button", class: "ref", title: id.startsWith("K") ? "Kante öffnen" : "Abschnitt öffnen",
            onclick: () => (id.startsWith("K") ? selectEdge(num, true) : showChunk(num)), text: id }), " ");
        }
      } else parent.append(document.createTextNode(p));
    }
  }
  function renderAnswerText(text) {
    const box = el("div", { class: "atext" });
    let list = null;
    for (const raw of String(text || "").split(/\r?\n/)) {
      const line = raw.trimEnd();
      const m = /^\s*[-*]\s+(.*)$/.exec(line);
      if (m) {
        if (!list) { list = el("ul"); box.append(list); }
        const li = el("li"); renderInline(m[1], li); list.append(li);
      } else {
        list = null;
        if (!line.trim()) continue;
        const p = el("p"); renderInline(line, p); box.append(p);
      }
    }
    return box;
  }
  function answerCard(q, showQuestion) {
    const ids = q.context_ids || [];
    return el("div", { class: "answer" },
      showQuestion ? el("div", { class: "qline", text: q.question }) : null,
      renderAnswerText(q.answer),
      el("div", { class: "info", text: ["Modus: " + (q.mode === "graph" ? "Graph" : "RAG"), ids.length + " Kontext-IDs",
        (q.tokens_in || 0) + " / " + (q.tokens_out || 0) + " Tokens", cents(q.cost_usd),
        (q.latency_s !== null && q.latency_s !== undefined ? Number(q.latency_s).toFixed(1) : "-") + " s"].join(" · ") }));
  }
  function renderHistory() {
    const h = $("history"); clear(h);
    const qs = (S.data && S.data.questions) || [];
    if (!qs.length) { h.append(el("p", { class: "muted small-text", text: "Noch keine Fragen." })); return; }
    for (const q of qs.slice().reverse()) h.append(answerCard(q, true));
  }
  async function ask(mode, invId) {
    return post("/api/investigations/" + invId + "/ask", { question: $("aq").value.trim(), mode });
  }
  async function doAsk(modes) {
    if (S.id === null) { toast("Erst eine Untersuchung öffnen."); return; }
    const question = $("aq").value.trim();
    if (!question) { toast("Bitte eine Frage eingeben."); return; }
    if (S.busyAsk) return;
    const invId = S.id;  // Antwort nur anzeigen, wenn noch dieselbe Untersuchung offen ist
    const data = S.data;
    S.busyAsk = true; $("ask-btn").disabled = true; $("both-btn").disabled = true;
    const out = $("answers"); clear(out);
    const grid = el("div", { class: modes.length > 1 ? "compare" : "" });
    out.append(grid);
    try {
      for (const m of modes) {
        if (S.id !== invId) break;
        $("ask-status").textContent = "Frage läuft (" + (m === "graph" ? "Graph" : "RAG") + ")…";
        try {
          const r = await ask(m, invId);
          if (S.id !== invId) break;
          const rec = { question, mode: m, answer: r.answer, context_ids: r.context_ids, tokens_in: r.tokens_in,
            tokens_out: r.tokens_out, cost_usd: r.cost_usd, latency_s: r.latency_s };
          data.questions.push(rec);
          grid.append(el("div", {}, modes.length > 1 ? el("h4", { text: m === "graph" ? "Graph" : "RAG" }) : null, answerCard(rec, false)));
        } catch (e) {
          if (S.id !== invId) break;
          grid.append(el("div", { class: "answer err", text: (m === "graph" ? "Graph" : "RAG") + ": " + e.message }));
        }
      }
      if (S.id === invId) { $("ask-status").textContent = ""; renderHistory(); }
      loadList();
    } finally {
      S.busyAsk = false; $("ask-btn").disabled = false; $("both-btn").disabled = false;
    }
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
    $("import-btn").addEventListener("click", () => $("import-file").click());
    $("import-file").addEventListener("change", (ev) => doImport(ev.target.files[0]));
    $("export-btn").addEventListener("click", doExport);
    for (const t of document.querySelectorAll(".tab")) t.addEventListener("click", () => switchTab(t.dataset.tab));
    for (const b of document.querySelectorAll(".seg-btn")) {
      b.addEventListener("click", () => {
        S.mode = b.dataset.mode;
        for (const x of document.querySelectorAll(".seg-btn")) x.classList.toggle("active", x === b);
      });
    }
    $("ask-form").addEventListener("submit", (ev) => { ev.preventDefault(); doAsk([S.mode]); });
    $("both-btn").addEventListener("click", () => doAsk(["rag", "graph"]));
    window.addEventListener("resize", () => { if (S.cy) S.cy.resize(); });
    loadList();
    // Direktlink: /#5 öffnet Untersuchung 5 (für Demo und Screenshots)
    const fromHash = () => { const n = parseInt(location.hash.slice(1), 10); if (n > 0) openInvestigation(n); };
    window.addEventListener("hashchange", fromHash);
    fromHash();
  }
  init();
})();
