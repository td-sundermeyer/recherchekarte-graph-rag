// Guided tour for the static demo: five short steps, each can click the real UI ("Show me").
// German or English depending on the browser language. Starts once by itself, can be restarted
// from the demo note. Uses window.__cy (the map) and stable element ids of the app.
(function () {
  "use strict";
  const de = (navigator.language || "de").toLowerCase().startsWith("de");
  const T = de ? {
    phone: "Am Handy liegen die Belege hinter dem Knopf „Panel“. Am Rechner siehst du Karte und Belege nebeneinander.",
    show: "Zeig es mir", next: "Weiter", back: "Zurück", close: "Tour beenden", done: "Fertig", step: "Schritt",
    start: "Tour starten",
    steps: [
      { title: "So liest du die Karte", body: "Die App hat Webquellen zu einer Frage gelesen und daraus diese Karte gebaut. Jeder Punkt ist eine Firma oder ein Produkt, jede Linie eine Beziehung aus einem Text." },
      { title: "Jede Linie hat einen Beleg", body: "Ein Klick auf eine Linie zeigt rechts das wörtliche Zitat und die Quelle. Code hat geprüft, dass der Satz dort wirklich steht.", act: "edge" },
      { title: "Verbindungen über Umwege", body: "Rechts stehen Firmen ohne direkten Beleg, die über Zwischenstationen zusammenhängen. „Abspielen“ zeigt den Weg Kante für Kante.", act: "path" },
      { title: "Das Lagebild", body: "Eine Zusammenfassung der ganzen Karte. Jede Aussage verweist auf geprüfte Kanten, ein Klick zeigt die Belege.", act: "brief" },
      { title: "Folgefragen", body: "Im Reiter „Fragen“ stehen gestellte Folgefragen, beantwortet über Textstellen (RAG) oder über das Netz (Graph). Neue Fragen sind in der Demo abgeschaltet.", act: "questions" },
      { title: "Jetzt du", body: "Wähle links eine andere Recherche, such eine Firma oder nutze „Verbindung finden“ für zwei beliebige Firmen.", end: true },
    ],
  } : {
    phone: "On a phone the evidence sits behind the \"Panel\" button. On a computer you see map and evidence side by side.",
    show: "Show me", next: "Next", back: "Back", close: "End tour", done: "Done", step: "Step",
    start: "Start tour",
    steps: [
      { title: "How to read the map", body: "The app read web sources for one question and built this map. Every dot is a company or product, every line a relationship taken from a text. The interface is in German." },
      { title: "Every line has evidence", body: "Click a line and the right panel shows the verbatim quote and its source. Code checked that the sentence really is in that source.", act: "edge" },
      { title: "Indirect connections", body: "On the right: companies without a direct quote that are linked through intermediate steps. \"Abspielen\" plays the path edge by edge.", act: "path" },
      { title: "The summary", body: "\"Lagebild\" summarises the whole map. Every statement points to checked edges.", act: "brief" },
      { title: "Follow-up questions", body: "The \"Fragen\" tab lists follow-up questions, answered from text passages (RAG) or through the graph. New questions are switched off in the demo.", act: "questions" },
      { title: "Your turn", body: "Pick another research on the left, search a company, or use \"Verbindung finden\" for any two companies.", end: true },
    ],
  };

  let i = 0, card = null, lit = [];
  const $ = (s) => document.querySelector(s);
  const store = { get: () => { try { return localStorage.getItem("rk-demo-tour"); } catch (_) { return null; } },
                  set: () => { try { localStorage.setItem("rk-demo-tour", "1"); } catch (_) { /* private mode */ } } };

  function light(...els) {
    lit.forEach((e) => e.classList.remove("demo-hl"));
    lit = els.filter(Boolean);
    lit.forEach((e) => e.classList.add("demo-hl"));
  }

  function pickEdge() {
    const cy = window.__cy;
    if (!cy) return null;
    const name = (n) => String(n.data("name") || "");
    const good = cy.edges("[status = 'belegt']").filter((e) => e.visible());
    const pref = good.filter((e) => /CATL|BMW|Volkswagen|Tesla/.test(name(e.source()) + name(e.target())));
    return (pref.length ? pref : good).first();
  }

  // A running path playback ends with Escape, the same key a visitor would press.
  function stopStory() {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  }

  const actions = {
    edge() {
      const e = pickEdge();
      if (!e || !e.length) return;
      window.__cy.animate({ center: { eles: e }, zoom: Math.max(window.__cy.zoom(), 1.2) }, { duration: 400 });
      e.emit("tap");
      light($("#tab-beleg"));
    },
    path() {
      const tab = $("#tabbtn-beleg");
      if (tab && tab.getAttribute("aria-selected") !== "true") tab.click();
      const back = $("#tab-beleg .back-link");
      if (back) back.click();
      setTimeout(() => {
        const b = $("#tab-beleg .play-btn");
        if (b) { light(b.closest(".bc-card, .surprise, li, div") || b); b.click(); }
      }, 250);
    },
    brief() {
      stopStory();
      const b = $("#brief-btn");
      if (b && !b.hidden) { light(b); setTimeout(() => b.click(), 150); }
    },
    questions() {
      stopStory();
      const t = $("#tabbtn-fragen");
      if (t) { t.click(); light($("#tab-fragen")); }
      setTimeout(() => {
        const d = $("#tab-fragen details.hist");
        if (d && !d.open) { d.open = true; d.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
      }, 250);
    },
  };

  function render() {
    const steps = T.steps;
    if (i >= steps.length) i = steps.length - 1;
    const s = steps[i];
    card.innerHTML = "";
    const h = document.createElement("div");
    h.className = "dt-head";
    h.textContent = T.step + " " + (i + 1) + " / " + steps.length;
    const x = document.createElement("button");
    x.type = "button"; x.className = "dt-x"; x.setAttribute("aria-label", T.close); x.textContent = "×";
    x.onclick = stop;
    h.append(x);
    const t = document.createElement("b"); t.textContent = s.title;
    const p = document.createElement("p"); p.textContent = s.body + (i === 0 && window.innerWidth < 900 ? " " + T.phone : "");
    const row = document.createElement("div"); row.className = "dt-row";
    if (i > 0) row.append(btn(T.back, "", () => { i--; render(); }));
    if (s.act) row.append(btn(T.show, "dt-show", () => actions[s.act]()));
    row.append(btn(s.end ? T.done : T.next, "dt-next", () => { if (s.end) stop(); else { i++; render(); } }));
    card.append(h, t, p, row);
  }

  function btn(text, cls, fn) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "dt-btn " + cls; b.textContent = text; b.onclick = fn;
    return b;
  }

  function start() {
    i = 0;
    if (!card) {
      card = document.createElement("div");
      card.id = "demo-tour"; card.setAttribute("role", "dialog"); card.setAttribute("aria-live", "polite");
      document.body.append(card);
    }
    card.hidden = false;
    const note = $("#demo-banner"); if (note) note.hidden = true;
    render();
  }

  function stop() {
    if (card) card.hidden = true;
    light();
    store.set();
    const note = $("#demo-banner"); if (note) note.hidden = false;
  }

  const css = document.createElement("style");
  css.textContent = "#demo-tour{position:fixed;left:12px;bottom:58px;width:236px;z-index:60;background:#fff;color:#1f1d3a;"
    + "border:1px solid #d9d6ff;border-radius:10px;box-shadow:0 10px 30px rgba(31,29,58,.18);padding:12px 14px;font:14px/1.45 system-ui,sans-serif}"
    + "#demo-tour b{display:block;font-size:15px;margin:2px 0 4px}#demo-tour p{margin:0 0 10px;color:#3d3a63}"
    + ".dt-head{display:flex;justify-content:space-between;align-items:center;font-size:11.5px;letter-spacing:.04em;color:#6b68a0;text-transform:uppercase}"
    + ".dt-x{border:0;background:none;font-size:18px;line-height:1;cursor:pointer;color:#6b68a0;padding:0 2px}"
    + ".dt-row{display:flex;gap:6px;flex-wrap:wrap}.dt-btn{border:1px solid #d9d6ff;background:#f6f5ff;color:#2b2950;border-radius:7px;padding:5px 10px;cursor:pointer;font:inherit;font-size:13px}"
    + ".dt-show{background:#efeeff;border-color:#b9b4ff}.dt-next{background:#4f46e5;border-color:#4f46e5;color:#fff;margin-left:auto}"
    + ".demo-hl{outline:3px solid #4f46e5!important;outline-offset:2px;animation:dtp 1.4s ease-in-out 2}"
    + "@keyframes dtp{50%{outline-color:#b9b4ff}}"
    + "@media (prefers-reduced-motion:reduce){.demo-hl{animation:none}}"
    + "@media (max-width:900px){#demo-tour{left:12px;right:12px;width:auto;bottom:12px}}";
  document.head.append(css);

  // Restart link in the demo note.
  document.addEventListener("DOMContentLoaded", () => {
    const note = $("#demo-banner");
    if (note) {
      note.append(document.createElement("br"));
      const a = document.createElement("a");
      a.href = "#"; a.textContent = T.start;
      a.onclick = (e) => { e.preventDefault(); start(); };
      note.append(a);
    }
  });

  // Start once by itself, when the map is drawn.
  let tries = 0;
  const wait = setInterval(() => {
    tries++;
    const cy = window.__cy;
    // Wait for the map and the right panel (the indirect connections load a moment later).
    if (cy && cy.edges().length && ($("#tab-beleg .play-btn") || tries > 24)) {
      clearInterval(wait);
      if (!store.get()) setTimeout(start, 400);
    } else if (tries > 80) clearInterval(wait);
  }, 250);
  window.__demoTour = { start, stop };
})();
