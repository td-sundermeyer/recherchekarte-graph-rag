// Demo-Zwischenstecker: beantwortet die /api-Anfragen der Oberfläche aus statischen Dateien in data/.
// Alles, was einen Server oder ein Sprachmodell braucht (neue Recherche, Fragen, Lagebild neu erzeugen,
// Kanten bewerten, Import, Löschen), ist abgeschaltet. Die Wegsuche ist eine Übersetzung von
// find_paths und orient_path aus app/retrieval.py.
(function () {
  "use strict";
  const realFetch = window.fetch.bind(window);
  const base = new URL("data/", document.baseURI).href;
  const cache = {};
  let lastInv = null;

  function load(name, asText) {
    if (!cache[name]) {
      cache[name] = realFetch(base + name).then(r => {
        if (!r.ok) { const e = new Error("fehlt"); e.status = 404; throw e; }
        return asText ? r.text() : r.json();
      });
    }
    return cache[name];
  }
  const json = (obj, status) => new Response(JSON.stringify(obj), { status: status || 200, headers: { "Content-Type": "application/json" } });
  const notInDemo = () => json({ detail: "In dieser Demo nicht enthalten." }, 404);
  const blocked = () => json({ detail: "In der Demo abgeschaltet. Neue Recherchen und KI-Fragen brauchen den Server und ein Sprachmodell. Hier siehst du fertige Recherchen mit allen Belegen." }, 403);

  // ---- Wegsuche (wie app/retrieval.py) ----
  const RANK = { belegt: 2, belegt_unscharf: 1, unbelegt: 0 };
  const bad = r => (r.verify_verdict === "traegt_nicht" ? 1 : 0);
  function findPaths(a, b, relations, maxHops, maxPaths) {
    const usable = relations.filter(r => (r.status === "belegt" || r.status === "belegt_unscharf") && r.user_decision !== "verworfen");
    usable.sort((x, y) => bad(x) - bad(y) || (RANK[y.status] || 0) - (RANK[x.status] || 0) || x.id - y.id);
    const adj = new Map();
    const link = (p, q, r) => { if (!adj.has(p)) adj.set(p, new Map()); if (!adj.get(p).has(q)) adj.get(p).set(q, r); };
    for (const r of usable) { if (r.subject_id === r.object_id) continue; link(r.subject_id, r.object_id, r); link(r.object_id, r.subject_id, r); }
    const found = [];
    const key = p => p.join(",");
    if (adj.has(a) && adj.has(b)) {
      const queue = [[a, [a], []]];
      let got = 0, steps = 0, head = 0;
      outer: while (head < queue.length && got < 2 && steps < 50000) {
        const [node, nodes, rids] = queue[head++];
        steps++;
        for (const [nb, r] of adj.get(node) || []) {
          if (nodes.includes(nb)) continue;
          if (nb === b) {
            const path = rids.concat([r.id]);
            const k = key(path), kr = key(path.slice().reverse());
            if (!found.some(f => key(f) === k || key(f) === kr)) { found.push(path); got++; if (got >= 2) break outer; }
          } else if (rids.length + 1 < maxHops) {
            queue.push([nb, nodes.concat([nb]), rids.concat([r.id])]);
          }
        }
      }
    }
    const byId = new Map(relations.map(r => [r.id, r]));
    found.sort((p, q) => p.length - q.length || p.reduce((s, x) => s + bad(byId.get(x)), 0) - q.reduce((s, x) => s + bad(byId.get(x)), 0));
    return found.slice(0, maxPaths);
  }
  function orientPath(rids, byId, start) {
    if (!rids.length) return [];
    const r0 = byId.get(rids[0]);
    const ends = [r0.subject_id, r0.object_id];
    let cur;
    if (rids.length > 1) {
      const r1 = byId.get(rids[1]);
      const shared = new Set([r1.subject_id, r1.object_id].filter(x => ends.includes(x)));
      cur = ends.find(n => !shared.has(n));
      if (cur === undefined) cur = ends[0];
    } else {
      cur = ends.includes(start) ? start : ends[0];
    }
    return rids.map(rid => {
      const r = byId.get(rid);
      const fwd = r.subject_id === cur;
      const nxt = fwd ? r.object_id : r.subject_id;
      const st = { relation_id: rid, from_id: cur, to_id: nxt, direction: fwd ? "vorwaerts" : "rueckwaerts", predicate: r.predicate, status: r.status };
      cur = nxt;
      return st;
    });
  }

  window.fetch = async function (input, opts) {
    const url = typeof input === "string" ? input : input.url;
    const u = new URL(url, location.href);
    const at = u.pathname.indexOf("/api/");
    if (at < 0) return realFetch(input, opts);
    const p = u.pathname.slice(at);
    const method = ((opts && opts.method) || (typeof input !== "string" && input.method) || "GET").toUpperCase();
    if (method !== "GET") return blocked();
    let m;
    try {
      if (p === "/api/investigations") return json(await load("investigations.json"));
      if (p === "/api/costs") return json(await load("costs.json"));
      if ((m = p.match(/^\/api\/investigations\/(\d+)$/))) { lastInv = m[1]; return json(await load("inv-" + m[1] + ".json")); }
      if ((m = p.match(/^\/api\/investigations\/(\d+)\/status$/))) return json(await load("status-" + m[1] + ".json"));
      if ((m = p.match(/^\/api\/investigations\/(\d+)\/suggestions$/))) return json(await load("suggestions-" + m[1] + ".json"));
      if ((m = p.match(/^\/api\/investigations\/(\d+)\/briefing$/))) return json(await load("briefing-" + m[1] + ".json"));
      if ((m = p.match(/^\/api\/investigations\/(\d+)\/report$/))) {
        const text = await load("report-" + m[1] + ".md", true);
        return new Response(text, { headers: { "Content-Type": "text/markdown; charset=utf-8", "Content-Disposition": 'attachment; filename="recherche-' + m[1] + '.md"' } });
      }
      if ((m = p.match(/^\/api\/investigations\/(\d+)\/path$/))) {
        const a = parseInt(u.searchParams.get("a"), 10), b = parseInt(u.searchParams.get("b"), 10);
        if (a === b) return json({ detail: "a und b müssen verschiedene Entitäten sein." }, 400);
        const inv = await load("inv-" + m[1] + ".json");
        const byId = new Map(inv.relations.map(r => [r.id, r]));
        return json({ paths: findPaths(a, b, inv.relations, 6, 3).map(rids => orientPath(rids, byId, a)) });
      }
      if ((m = p.match(/^\/api\/chunks\/(\d+)$/))) {
        const ids = lastInv ? [lastInv] : [];
        const all = await load("investigations.json");
        for (const r of all) if (!ids.includes(String(r.id))) ids.push(String(r.id));
        for (const id of ids) { const map = await load("chunks-" + id + ".json"); if (map[m[1]]) return json(map[m[1]]); }
        return notInDemo();
      }
      return notInDemo();
    } catch (e) {
      return notInDemo();
    }
  };
})();
