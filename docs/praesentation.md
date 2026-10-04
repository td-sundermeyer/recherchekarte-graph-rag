# Präsentation: Materialsammlung

Zweck: Rohmaterial für Dorians Gamma-Folien (15 bis 30 Minuten, Abschlussprojekt Modul „KI-Analyst“). Alle Zahlen stammen aus `data/recherche.db` (Stand 04.10.2026, nur lesend ausgewertet) oder aus den genannten Dateien. Wo Daten fehlen, steht „[Dorian ergänzen]“.

Begriffsdisziplin für alle Folien: „graphgestützte RAG“ (nicht „Microsoft GraphRAG“), kein „eigenes Modell trainiert“, die App ist eine Pipeline und kein Agent. Claude Code mit Unteragenten darf beim BAUEN so heißen.

Problemstellung (Entwurf): KI-Recherche liefert schnelle Antworten, aber man kann nicht nachprüfen, welche Verbindung auf welcher Quelle beruht, und jede Folgefrage beginnt bei null.

Leitfrage: Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG-Suche, und wann ist sie nur zusätzlicher Aufwand?

Roter Faden: Projekt 1 (Bewerbungsassistent, Make) und Projekt 2 (PROVENANCE, n8n) folgen „keine Aussage ohne Beleg“. Dieses Projekt überträgt das auf Recherche, als eigener Code.

---

## 1. Foliengliederung (Vorschlag, 15 Folien, ca. 20 Minuten)

| Nr | Folie | Inhalt | Min |
|---|---|---|---|
| 1 | Titel | Recherchekarte: Beziehungen recherchieren, jede Kante mit Beleg. Name, Modul, Datum | 0:30 |
| 2 | Problemstellung | KI-Antworten sind schnell, aber nicht prüfbar. Welche Verbindung steht auf welcher Quelle? Jede Folgefrage beginnt bei null. Beispiel: ein Modell schreibt „A beliefert B“, die Quelle sagt es nicht | 1:30 |
| 3 | Leitfrage und Roter Faden | Wann hilft graphgestützte Suche gegenüber RAG, wann ist sie Mehraufwand? Projekt 1 (Make), Projekt 2 (n8n), Projekt 3 (eigener Code): gleiches Prinzip „keine Aussage ohne Beleg“ | 1:00 |
| 4 | Lösung in einem Bild | Frage, Suche, Seiten, Abschnitte, Extraktion mit Zitat, Gate, Karte, Folgefragen. Screenshot der Karte (Untersuchung 17) | 1:30 |
| 5 | Tools und Werkzeuge | Claude (Konzept), Claude Code mit Unteragenten (Bauen), NotebookLM, Perplexity, ChatGPT (Baselines), Gamma (diese Präsentation). Zuordnung zu 3 Bereichen: [Dorian ergänzen, welche Bereiche der Kurs nennt] | 1:30 |
| 6 | Fachbegriffe 1: Retrieval | RAG, Embedding, Vektor, Kontextfenster, Inferenz. Je ein Satz plus Fundstelle im Projekt (siehe Abschnitt 6) | 1:30 |
| 7 | Fachbegriffe 2: Zuverlässigkeit | Structured Output, Halluzination (Quellen und Zitate), Evidenz-Gate als Gegenmittel. Beispiel: „CATL sonstiges Volkswagen“ ohne CATL im Zitat | 2:00 |
| 8 | Prompting | V1 bis V3 Extraktion, A-V1 und A-V2, S-V1 und S-V2 als Vorher/Nachher mit Zahl (Abschnitt 3) | 2:30 |
| 9 | Fünf Ebenen und KI-Kompass | Modell, Plattform, Werkzeug, Infrastruktur. Ausdrücklich Pipeline, kein Agent. Datenschutzampel grün, EU-Server gegen US-API offen benannt | 1:30 |
| 10 | Live-Demo | 5 Minuten, Drehbuch in Abschnitt 4 | 5:00 |
| 11 | Vergleich mit Baselines | NotebookLM, Perplexity, ChatGPT gleiche Frage, Tabelle von Dorian (Abschnitt 7). RAG gegen Graph aus `docs/eval.md` | 2:00 |
| 12 | Biases | Selection Bias (Suche), Confirmation Bias (Frage unterstellt Verbindung), Automation Bias (Vertrauen in die Karte). Beispiel „TSMC major customers Apple Nvidia AMD“ | 1:30 |
| 13 | Chancen und Grenzen | Konkrete Beispiele aus `fehler.md` und `eval.md` (Abschnitt 5) | 1:30 |
| 14 | Betriebliche Anwendung und Weiterentwicklung | Lieferantenrisiko, Wettbewerbsanalyse, Due Diligence. Danach: Aliase, Deployment, größere Auswertung | 1:30 |
| 15 | Lernentwicklung und Fazit | Eigene Reflexion von Dorian, Antwort auf die Leitfrage, Einordnung ins KI-Umfeld | 1:30 |

Summe der Einzelwerte: 27,5 Minuten. Auf ca. 20 Minuten kommen: Demo auf 3 Minuten (minus 2), Folien 6 und 7 zu einer verbinden (minus 1,5), Folie 3 in Folie 2 ziehen (minus 1), Folie 11 auf 1 Minute (minus 1), Folien 13 und 14 zu einer verbinden (minus 1,5), Folie 5 auf 1 Minute (minus 0,5). [Dorian beim Üben mit Stoppuhr prüfen, die Minuten sind Schätzungen.]

**15 Minuten:** Folien 3, 11 und 14 streichen oder je auf einen Satz in anderen Folien verschieben, Folie 6 und 7 zusammenlegen, Demo auf 3 Minuten (Schritte 1 bis 4 und ein Modus-Vergleich), Prompting auf 1 Minute (nur V1 gegen V3 und S-V1 gegen S-V2).

**30 Minuten:** Dazu: Folie zum Gate im Detail (Ablauf in 7 Schritten, `README.md`), Architektur-Diagramm aus `docs/architektur.md`, Folie zu Kosten und Kostenbremse, RAG gegen Graph mit den 5 Testfragen einzeln, Demo auf 8 Minuten mit einem zweiten Thema (Untersuchung 14).

---

## 2. Kennzahlen mit Herkunft

Hinweis zur Zählung: `n_belegt` und `n_unscharf` in `stats_json` zählen Belege (Zeilen in `evidence`), nicht Kanten. Eine Kante kann mehrere Belege haben, deshalb ist die Summe größer als die Kantenzahl (Untersuchung 8: 80 + 62 Belege, 104 Kanten). Die Tabelle trennt beides. Kanten zählen nach Gesamtstatus (bester Beleg).

### Aktuelle gute Läufe (Suchverbesserung S-V2, Prompt V3)

| Kennzahl | Kamerasensoren (ID 14) | Batterie (ID 17) | TSMC (ID 8, vor S-V2) |
|---|---|---|---|
| Frage | Hersteller von Kamerasensoren für Apple, Samsung, Xiaomi, Google | Batteriezellenhersteller für VW, BMW, Mercedes-Benz, Tesla, Stellantis, und Beteiligungen | Kunden, Konkurrenten, Technologien von TSMC |
| Angefragte Quellen | 20 | 20 | 20 |
| Quellen gelesen | 13 | 13 | 12 |
| Abschnitte gesamt / extrahiert | 36 / 26 | 24 / 23 | 58 / 28 |
| Kanten | 50 | 43 | 104 |
| Kanten belegt / unscharf / unbelegt | 34 / 12 / 4 | 28 / 15 / 0 | 58 / 46 / 0 |
| Entitäten | 99 | 72 | 140 |
| Belege gesamt | 51 | 54 | 142 |
| Gate-Quote (Belege nicht unbelegt) | 0,902 | 1,000 | 1,000 |
| Quellen, die Kanten tragen | 11 | 12 | 11 |
| Kosten je Untersuchung | 2,49 Cent (0,0249 USD) | 1,98 Cent (0,0198 USD) | 3,58 Cent (0,0358 USD) |
| Laufzeit | 34,0 s | 27,9 s | 45,2 s |
| Eskalationen nano zu mini | 0 | 0 | 0 |
| Tokens ein / aus | 60438 / 13516 | 43077 / 10695 | 89501 / 21006 |

Herkunft: Tabellen `investigations` (stats_json, cost_usd, runtime_s), `relations`, `evidence`, `entities` in `data/recherche.db`, Untersuchung-ID in der Spaltenüberschrift. „Quellen, die Kanten tragen“ ist die Zahl verschiedener Quellen hinter den Belegen (Abfrage über `evidence`, `chunks`).

Auffälligkeit zum ehrlichen Berichten (ID 14): 32 der 50 Kanten sind `nutzt_technologie`, nur 1 ist `liefert_an`. Die Karte ist größer geworden, beantwortet die Leitfrage „Wer liefert Sensoren?“ aber nur schwach. [Dorian in der Karte prüfen, ob Sony oder Samsung als Sensorlieferant auftauchen, das wurde hier nicht geprüft.] Quote 0,902 ist der niedrigste Wert, 5 unbelegte Belege (4 Kanten).

### Vorher/Nachher der Suchverbesserung

| Thema | Vorher (Untersuchung, Kanten) | Nachher (Untersuchung, Kanten) | Herkunft |
|---|---|---|---|
| Kamerasensoren | ID 9: 6 Kanten, 22,6 s, 0,88 Cent | ID 14: 50 Kanten, 34,0 s, 2,49 Cent | DB, `docs/prompts.md` S-V2 |
| Batterie (20 Quellen, mit Beteiligungen) | ID 7: 26 Kanten (8 belegt, 18 unscharf), 25,8 s, 1,65 Cent | ID 17: 43 Kanten (28 belegt, 15 unscharf), 27,9 s, 1,98 Cent | DB |
| TSMC, Suchanfrage wörtlich gegen Stichworte | ID 3: 0 Kanten (7 von 8 Quellen Duden-Seiten, `fehler.md`) | ID 5: 45 Kanten, 1,31 Cent, 21,6 s | DB, `fehler.md` |

Kosten steigen mit der Kantenzahl, weil die Ausgabetokens der Extraktion überwiegen (ID 14: 13516 Ausgabetokens gegen 6 Kanten in ID 9 mit 2454).

### Frühe Läufe (Untersuchung 1, Prompt V2, 10 Quellen)

| Kennzahl | Wert | Herkunft |
|---|---|---|
| Kanten | 19 (17 belegt, 2 unscharf, 1 unbelegt) | Untersuchung 1, `docs/eval.md` |
| Gate-Quote | 0,95 | Untersuchung 1, stats_json |
| Kosten / Laufzeit | 0,99 Cent (0,009934 USD), 14,8 s | Untersuchung 1 |
| Eskalationen | 1 | Untersuchung 1 |

Hinweis: HANDOFF und README nennen für die Batterie-Frage „0,7 bis 1,0 Cent“. Das stammt aus mehreren Läufen. Die DB enthält für Untersuchung 1 den Wert 0,99 Cent. Die Untersuchungen 2, 10, 11, 13, 15, 16 sind Importkopien mit identischen Zahlen (Tests des Imports), nicht als eigene Läufe zählen.

### Folgefragen RAG gegen Graph

| Kennzahl | RAG | Graph | Herkunft |
|---|---|---|---|
| Mittel Kosten je Frage (5 Testfragen) | 0,404 Cent | 0,432 Cent | `docs/eval.md`, Untersuchung 1 |
| Mittel Latenz | 2,0 s | 2,6 s | `docs/eval.md` |
| Mittel Kontexte | 8,0 | 18,6 | `docs/eval.md` |
| Mittel Eingabetokens | 4813 | 5314 | `docs/eval.md` |
| Mittel Kosten, alle Originalfragen der Untersuchungen 1, 2, 5 (11 RAG, 17 Graph) | ca. 0,445 Cent | ca. 0,432 Cent | Tabelle `questions`, eigene Mittelung, ohne Importkopien |
| Mittel Latenz, dieselben Fragen | ca. 3,1 s | ca. 3,3 s | `questions` |

Zu den Läufen 14 und 17 gibt es keine Folgefragen in der DB. [Vor der Demo 3 bis 5 Folgefragen stellen und Kosten ergänzen.] Die Spalte „Korrekt? (Dorian)“ in `docs/eval.md` ist noch leer. Ohne sie ist „Graph ist besser“ keine bewertete Aussage. Fünf Fragen auf einer Quelle sind keine Statistik (so steht es in `eval.md`).

### Entwicklungskosten und Umfang

| Kennzahl | Wert | Herkunft |
|---|---|---|
| Gesamtkosten Modellaufrufe | 0,2571 USD (ca. 26 Cent) | `llm_calls`, 294 abgerechnete Aufrufe, Zeitraum 04.10.2026 18:14 bis 18:54 UTC |
| Davon Extraktion nano | 0,1558 USD (310 Aufrufe in der Tabelle, davon 0 Fehler) | `llm_calls`, purpose extract |
| Davon Antworten Graph / RAG | 0,0567 USD / 0,0345 USD | `llm_calls`, answer_graph, answer_rag |
| Davon Eskalation mini, Embeddings, Entitätsrückfall, Suchanfragen | 0,0042 / 0,0045 / 0,0006 / 0,0007 USD | `llm_calls` |
| Fehlgeschlagene Aufrufe | 0 | `llm_calls.ok` |
| Tests | 60 gesammelt (pytest `--collect-only`, inklusive `tests/e2e/test_ui.py`) | Lauf nur gesammelt, nicht ausgeführt. HANDOFF nennt 48 grün zum Zeitpunkt davor [Dorian oder Claude vor der Folie `pytest -q` laufen lassen] |
| Kostenbremsen | 0,25 USD je Untersuchung, 0,05 USD je Folgefrage, 5,0 USD global | `README.md`, `app/pricing.py` |
| Abweichung | HANDOFF nennt „ca. 0,15 USD“ OpenAI Gesamtkosten, die DB summiert 0,2571 USD. Spätere Läufe sind dazugekommen. Die Importkopien (294 Zeilen mit 0 USD) sind nicht doppelt gezählt. Echte Kosten außerhalb der DB (z. B. Tests, die nicht über `llm_calls` laufen): unbekannt | DB, `HANDOFF.md` |

Nicht in `llm_calls`: Kosten von Claude (Konzept, Vibe-Coding mit Claude Code). [Dorian ergänzen, falls er das Abo oder Verbrauch nennen will.]

---

## 3. Prompting: Vorher/Nachher (Herkunft: `docs/prompts.md`, Zahlen aus der DB)

Folienidee: je Version eine Karte mit „Problem“, „Änderung im Prompt“, „Zahl danach“.

### Extraktion

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| V1 | Ausgangsbasis. 29 Kanten, alle „belegt“, aber 7 aus Aufzählungen („Die Platzhirsche heißen CATL und LG Chem“ als `sonstiges`), `produziert` statt `liefert_an` bei „Zellen für BMW“, Zitate ohne eine der beiden Entitäten | Erste Fassung: nur explizite Beziehungen, wörtliches Zitat, feste Prädikate | Basis: 29 Kanten, 7 Aufzählungskanten |
| V2 | siehe V1 | Gemeinsame Nennung ist keine Beziehung. Zitat muss beide Namen enthalten. Prädikate mit Richtung und Beispiel. `produziert` nie mit Unternehmen als Objekt | 21 Kanten, 17 belegt, 5 unscharf, 0 Aufzählungskanten. Kosten gleich (0,71 Cent) |
| V3 | „VW gründete 2022 Power-Co“ wurde als historisch gelesen, Mutter und Tochter vertauscht | Zeitbezug heißt: besteht die Beziehung noch, nicht wann sie begann. Richtungsbeispiel für `gehoert_zu` | 2 von 2 Läufen auf demselben Abschnitt korrekt, 0,14 bis 0,16 Cent je Abschnitt |

Hinweis: Die Zahl 29 Kanten (V1) steht nur in `prompts.md`, nicht in der heutigen DB (dort beginnt Untersuchung 1 bei V2). Quelle für die Folie: `docs/prompts.md`.

### Antwort

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| A-V1 | Fehlt-Satz wurde pauschal an Antworten mit Treffern angehängt, am Ende Angebote („Wenn du möchtest …“) | Guardrails: nur Kontext, Verweise [K] und [A], Pfade statt direkter Beziehung | Basis |
| A-V2 | siehe oben | Fehlt-Satz nur bei völligem Fehlen oder gezielt für den fehlenden Teil, keine Einleitung, keine Angebote | Test „Welche Zellhersteller beliefern BMW und Stellantis?“: RAG nennt 2 Lieferbeziehungen (8 Kontexte), Graph 6 (21 Kontexte), beide ohne falschen Anhängsatz |

In `eval.md` (Frage 3, „Beliefert Svolt Tesla?“) antworten beide Modi korrekt mit dem Fehlt-Satz. Gutes Beispiel für „keine Aussage ohne Beleg“.

### Suchanfragen

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| S-V1 | Wörtliche Frage als Suchbegriff lieferte Duden-Seiten zu „welche“. TSMC: 0 Kanten | 3 Stichwortanfragen, Namen der Frage behalten, keine ergänzen | TSMC 0 auf 45 Kanten. Schwäche: Anfragen 8 bis 10 Wörter, Modell ergänzte Namen („Sony Samsung LG“) |
| S-V2 | Lange Anfragen, Bing trifft Einzelwörter, Baumärkte und Preisvergleiche als Quellen | 4 Anfragen mit 2 bis 4 Wörtern, Namen verteilen, Platzhalter statt echter Beispielnamen, Code streicht ergänzte Namen (`strip_added_names`), News-Kategorie zuerst, Junk-Domains gefiltert | Kamerasensoren 6 auf 50 Kanten, Batterie 26 auf 43 Kanten (jeweils 20 Quellen) |

Lehre für die Folie (aus `fehler.md`): Ein Namensfilter über Großschreibung traf auch deutsche Substantive („Belieferung“). Das kleine Modell übernahm Beispielnamen aus dem Prompt. Prompt und Code müssen zusammenarbeiten, ein Prompt allein reicht nicht.

---

## 4. Demo-Drehbuch (5 Minuten)

Vorbereitung vor dem Vortrag (nicht auf der Bühne):
1. App lokal starten (`.venv\Scripts\python -m uvicorn app.main:app --port 8000`) oder, falls bis dahin deployt, die produktive Adresse [Dorian ergänzen, Deployment ist laut HANDOFF Stand 04.10.2026 nicht erfolgt].
2. Die Läufe 14 und 17 liegen in der lokalen DB. Die Dateien `demo/demo_*.json` enthalten noch die alten Läufe (Kamera 6 Kanten, Batterie 26 Kanten). Für den Rückfall neu exportieren: `.venv\Scripts\python -m app.cli export 17 demo/demo_batterie.json` und `.venv\Scripts\python -m app.cli export 14 demo/demo_kamera.json`. `demo/README.md` ist ebenfalls vor der Suchverbesserung entstanden und müsste dann angepasst werden. [Nicht von mir geändert, nur ein Hinweis.]
3. Mit Direktlink testen: `http://127.0.0.1:8000/#17`. Browserfenster breit, Zoom so, dass Knotenbeschriftungen lesbar sind.
4. Folgefragen vorher einmal stellen (Kosten und Antwort ansehen), damit nichts Überraschendes erscheint.

| Schritt | Min | Aktion | Sagen |
|---|---|---|---|
| 1 | 0:30 | Direktlink `/#17` öffnen (Batterie, 43 Kanten) | Frage, 20 Quellen, 13 gelesen, 1,98 Cent, 27,9 s. Keine Live-Recherche, sie dauert 30 bis 45 s und braucht Netz |
| 2 | 1:00 | Karte zeigen, Filter „Beziehungstyp = liefert_an“ | 16 Kanten `liefert_an`, 11 `besitzt_beteiligung` (DB, ID 17). Ein Fließtext würde das verstecken |
| 3 | 1:00 | Eine Kante anklicken, Belegpanel öffnen | Wörtliches Zitat, Quelle, Abschnitt, Gate-Status. Eine `belegt`-Kante und eine `belegt_unscharf`-Kante gegenüberstellen. [Dorian vorher zwei geeignete Kanten in ID 17 aussuchen und hier eintragen] |
| 4 | 0:30 | Kante verwerfen und bestätigen | Nutzerentscheidung, verworfene Kanten bleiben blass und fließen nicht in den Graph-Kontext |
| 5 | 1:30 | Folgefrage, Modus „Beide vergleichen“ | Frage unten. RAG und Graph nebeneinander, [K]- und [A]-Verweise zeigen und anklicken |
| 6 | 0:30 | Eine unbelegte Aussage zeigen: Fragetyp „keine Beziehung“ | Der feste Satz „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ |

Folgefragen (vorher ausprobieren, Antwort kann abweichen):
- Beide Modi: „Welche Zellhersteller beliefern BMW?“ (in `eval.md` an Untersuchung 1 getestet: Graph vollständiger, nennt BYD, RAG lässt BYD aus). Auf ID 17 noch nicht getestet. [Dorian ergänzen, ob das Ergebnis gleich ist]
- Beide Modi: „Welche Autohersteller teilen sich einen Zulieferer?“ (Graph kennzeichnet unscharf belegte Kante, RAG kennt keinen Status).
- Fehlt-Satz: „Beliefert Svolt Tesla?“ (in Untersuchung 1 beide Modi korrekt ohne Treffer). Auf ID 17 [Dorian prüfen].
- Optional zweites Thema: `/#14` (Kamerasensoren, 50 Kanten), ehrlich zeigen, dass dort kaum `liefert_an`-Kanten stehen.

Rückfall bei Netzproblemen:
- Alles läuft lokal und die Daten liegen in SQLite. Nur Folgefragen brauchen die OpenAI-API (Embedding, Antwort). Ohne Netz: Karte und Belegpanel funktionieren weiter, Folgefragen nicht.
- Dann zuerst Antworten aus Screenshots zeigen (Abschnitt 8). Zweitens: JSON importieren über „JSON importieren“ in der Kopfzeile oder `.venv\Scripts\python -m app.cli import demo/demo_batterie.json`, falls die DB nicht verfügbar ist.
- Keine neue Untersuchung live starten. Sie braucht SearXNG (Server in der EU) und die API.

---

## 5. Reflexion

### Chancen
- Prüfbarkeit statt Vertrauen: jede der 43 Kanten in ID 17 hängt an einem wörtlichen Zitat mit Quelle und Abschnitt.
- Das Gate ist eine reine Funktion ohne Modell, mit Tests (`tests/test_gate.py`, 13 Tests). Es fand reale Fehler (siehe unten).
- Folgefragen bauen auf dem Bestand auf statt bei null. Graph-Modus markiert unscharf belegte Aussagen, RAG kann das nicht (Frage 2 in `eval.md`).
- Kosten sind klein: 1,98 Cent je Untersuchung (ID 17), ca. 0,4 Cent je Folgefrage.

### Grenzen (konkrete Beispiele)

| Grenze | Beispiel | Herkunft |
|---|---|---|
| Gate prüft Zitat im Abschnitt, nicht Wahrheit | „belegt“ ist kein Wahrheitsbeweis. Quelle von 2024 sagt „Bau aktuell zum Stillstand“, das Modell kennzeichnet den Stand nicht als veraltet | `README.md`, `eval.md` Frage 4 |
| Gate-Lücke war real | „CATL sonstiges Volkswagen“ war belegt, obwohl CATL nicht im Zitat stand. Verschärfung: Entitäten nur im Abschnitt ergeben höchstens `belegt_unscharf` | `fehler.md` |
| Extraktionsfehler wandern in Antworten | Power-Co (Gründung 2022) wurde als „historisch“ eingestuft, der Graph-Modus übernahm das. Behoben in V3 | `eval.md` Frage 5, `prompts.md` V3 |
| Überdehnung auch bei RAG | ACC wurde als Tochterfirma gelistet, obwohl der Abschnitt das nicht sagt | `eval.md` Frage 5 |
| Datenbasis klein | Eine Quelle trug fast alle Kanten, 5 Fragen sind keine Statistik, „Korrekt?“-Spalte noch leer | `eval.md` |
| Selection Bias der Suche | Das Modell schrieb „TSMC major customers Apple Nvidia AMD“, obwohl die Frage keine Kunden nannte. Prompt verbietet es, ein Rest bleibt | `fehler.md` |
| Suche scheitert still | Wörtliche Frage ergab 0 Kanten (Duden-Seiten). Kamerasensoren zeigen Wirkung der Suche: 6 gegen 50 Kanten, aber Relevanz offen (32 von 50 Kanten `nutzt_technologie`) | `fehler.md`, DB ID 9 und 14 |
| Entitätsauflösung einfach | „TSMC“ und „Taiwan Semiconductor Manufacturing“ bleiben getrennte Knoten. Typzuordnung schwankt (AMD mal Unternehmen, mal Marke) | `HANDOFF.md` |
| Kleine Modelle irren bei API-Details | Unteragent (Haiku) nannte falschen Parameter für Structured Outputs, am echten Aufruf geprüft | `fehler.md` |
| Unteragent mit zu viel Rechten | Beendete per `taskkill` alle `python.exe`. Regel in `AGENTS.md` | `fehler.md` |
| Aussagen sind nur so gut wie die öffentlichen Quellen | Keine PDFs, keine Seiten hinter Login, höchstens 8 Abschnitte je Quelle, davon 3 an die Extraktion | `README.md` |
| Datenschutz | Server in der EU (Hetzner), aber Abschnitte und Fragen gehen an die OpenAI-API (USA). Deshalb nur öffentliche Quellen | `README.md` |

### Betriebliche Anwendung (Szenarien, [Dorian bewertet Realitätsnähe])
1. Lieferantenrisiko: Wer beliefert wen, wo teilen sich Kunden einen Zulieferer (Frage 2 in `eval.md`), welche Kante ist nur unscharf belegt? Einkauf prüft Zitate statt Fließtext.
2. Wettbewerbsanalyse: Konkurrenz, Kooperationen und genutzte Technologien eines Unternehmens (TSMC, ID 8: 104 Kanten, Prädikate `konkurriert_mit`, `nutzt_technologie`).
3. Due Diligence: Beteiligungen und Konzernstruktur (Batterie-Frage mit „Beteiligungen“, ID 17: 11 Kanten `besitzt_beteiligung`). Hier gilt verschärft: nur öffentliche Quellen, keine vertraulichen Dokumente in der US-API. Für vertrauliche Daten wäre ein lokales oder EU-gehostetes Modell nötig [Dorian prüfen, nicht umgesetzt].

Voraussetzung in jedem Fall: Mensch bestätigt oder verwirft Kanten (Automation Bias begrenzen).

### Weiterentwicklung (aus `HANDOFF.md` „Später“ und Bauplan „nach dem Kurs“)
- Abkürzungen als Aliase zusammenführen („Taiwan Semiconductor Manufacturing (TSMC)“ zu TSMC).
- Typzuordnung stabilisieren, Kantenbeschriftungen bei dichten Graphen lesbarer machen (`HANDOFF.md`).
- Deployment hinter Coolify mit Basic Auth (vorbereitet, nicht deployt).
- Größere Auswertung: mehr Fragen, mehrere Quellen, Spalte „Korrekt?“ von Dorian bewertet.
- Weitere Punkte aus dem Bauplan: [Dorian ergänzen, der Bauplan wurde für dieses Dokument nicht gelesen].
- Echte Pfade (A über B zu C) in Antworten, bisher nur gemeinsame Lieferanten (`eval.md` Frage 2).

### Lernentwicklung (Platzhalter, nicht von mir ausgefüllt)
Leitfragen für Dorian:
- Was konnte ich vor Projekt 1 (Make) nicht, was kann ich jetzt?
- Was war der Unterschied zwischen Make, n8n und eigenem Code beim Bauen? Wo war Claude Code schneller, wo musste ich eingreifen?
- Welcher Fehler hat mich am meisten überrascht (Gate-Lücke, Suchanfragen, Unteragent)?
- Was würde ich beim nächsten Mal zuerst prüfen, bevor ich einem Modell vertraue?
- Welche Fachbegriffe habe ich erst durch das Bauen wirklich verstanden?
- [Dorian ergänzen]

### Einordnung ins KI-Umfeld
- Fünf Ebenen: Modell (gpt-5.4-nano und gpt-5.4-mini, Embeddings text-embedding-3-small), Plattform (OpenAI Responses API), Werkzeug (Recherchekarte), Infrastruktur (Hetzner, Coolify, SearXNG, SQLite). Ausdrücklich kein Agent: feste Schritte, keine Werkzeugauswahl durch ein Modell, reproduzierbar und günstiger.
- Graphgestützte RAG hier als einfache Variante (Kanten-Nachbarschaft plus Abschnitte), keine Umsetzung von Microsoft GraphRAG (keine Community-Zusammenfassungen).
- Kein Modell trainiert, nur Prompts, Schemas und Code.
- KI-Kompass auf das eigene Werkzeug: [Dorian ergänzen, die Dimensionen des Kurses einsetzen und bewerten].
- Datenschutzampel: grün, weil nur öffentliche Quellen. Offen benannt: Server in der EU, Modellaufrufe an die US-API.
- Konkurrenz und Alternativen: NotebookLM (Quellen-RAG und Mindmap), Perplexity (Websuche mit Quellen), ChatGPT. Eigener Mehrwert hier: Zitatprüfung durch das Gate, Kantenentscheidung durch den Menschen, Folgefragen im Graph-Modus. Ob das für Nutzer relevant ist, zeigt erst der Vergleich in Abschnitt 7.

### Antwort auf die Leitfrage (Entwurf, nach Dorians Vergleich anpassen)
Auf dem vorliegenden Material: Graph war bei Frage 1 vollständiger (BYD) und kennzeichnete unscharfe Belege, bei den Fragen 3, 4 und 5 war RAG gleichwertig (`eval.md`). Der Mehrwert liegt bei Beziehungsfragen über mehrere Einträge und bei der Prüfbarkeit, nicht bei einfachen Einzelfragen. Kosten und Latenz liegen praktisch gleich (0,404 gegen 0,432 Cent). Zusätzlicher Aufwand: Extraktion und Gate kosten bei jeder Untersuchung Zeit und Geld (ID 17: 1,98 Cent, 27,9 s) und die Qualität hängt an der Suche. Belastbar ist das nur mit größerer Auswertung. Status: plausible Annahme, nicht bestätigt.

---

## 6. Fachbegriffe

| Begriff | Ein-Satz-Erklärung | Wo im Projekt |
|---|---|---|
| RAG (Retrieval Augmented Generation) | Das Modell bekommt passende Textstellen aus einem Bestand mitgeliefert und antwortet nur darauf. | Modus RAG, `app/retrieval.py` (`vector_search`, `build_context`), `app/answer.py` |
| Graphgestützte RAG | Zusätzlich zu Textstellen bekommt das Modell Kanten aus einem Beziehungsgraph und deren Belege. | Modus Graph, `app/retrieval.py` (`match_entities`, `graph_neighborhood`, `_bfs`) |
| Embedding | Ein Text wird in eine Zahlenliste umgewandelt, die seine Bedeutung abbildet. | `app/llm.py` (`embed`), Modell text-embedding-3-small, Tabelle `chunks` (BLOB) |
| Vektor | Die Zahlenliste eines Embeddings. Ähnliche Bedeutung bedeutet kleiner Winkel (Kosinus). | `app/retrieval.py` (`vector_search`, numpy), Vorfilter in `app/pipeline.py` |
| Kontextfenster | Die Textmenge, die ein Modell pro Aufruf sehen kann. Deshalb Abschnitte à 800 Token und höchstens 8 je Quelle. | `app/chunking.py`, Kontextbau in `app/retrieval.py` (`build_context`, höchstens 30 Kanten, 12 Abschnitte) |
| Inferenz | Der Moment, in dem ein trainiertes Modell eine Antwort berechnet und Tokens kostet. | Jeder Aufruf in `app/llm.py`, protokolliert in `llm_calls` |
| Structured Output | Das Modell muss in einem festen JSON-Schema antworten, nicht in freiem Text. | `app/llm.py` (`structured`, `json_schema` strict), Schemas in `app/prompts.py`, Auswertung `app/extract.py` |
| Halluzination | Das Modell formuliert Inhalte, die nicht in der Quelle stehen. | Hauptrisiko, Gegenmittel Gate und Antwortprompt A-V2 |
| Quellen- und Zitationshalluzination | Erfundenes oder falsch zugeordnetes Zitat oder erfundene Quelle. Ziel des Gates. | `app/gate.py` (`gate`), `app/normalize.py`, Beispiel „CATL sonstiges Volkswagen“ in `fehler.md` |
| Evidenz-Gate | Reine Funktion, die prüft, ob das Zitat im Abschnitt steht und beide Entitäten belegt sind. | `app/gate.py`, `tests/test_gate.py` |
| Selection Bias | Die Auswahl der Quellen verzerrt das Ergebnis. | `app/search.py` (`strip_added_names`, `search_many`), Prompt S-V2, Beispiel „Apple Nvidia AMD“ in `fehler.md` |
| Confirmation Bias | Eine Frage, die eine Verbindung unterstellt, erzeugt bestätigende Belege. | Antwortprompt (fester Fehlt-Satz), Test „Beliefert Svolt Tesla?“, `eval.md` Frage 3 |
| Automation Bias | Menschen vertrauen einer sauber aussehenden Karte zu stark. | Status „belegt_unscharf“ sichtbar, Kanten bestätigen oder verwerfen (`user_decision`), Widersprüche rot (`app/conflicts.py`) |
| Pipeline (kein Agent) | Feste Abfolge von Schritten, ein Modell wählt keine Werkzeuge. | `app/pipeline.py`, `docs/architektur.md` |
| Kostenbremse | Abbruch, wenn ein Budget überschritten wird. | `app/pricing.py`, `llm_calls`, Einstellungen `MAX_COST_PER_INVESTIGATION_USD`, `MAX_TOTAL_COST_USD` |
| Eskalation | Schwacher Abschnittsergebnis wird einmal mit dem größeren Modell wiederholt. | `app/extract.py` (`extract_chunk`), nano zu mini. In ID 14, 17, 8: 0 Eskalationen |
| Entitätsauflösung | Verschiedene Schreibweisen derselben Organisation werden zu einem Knoten. | `app/normalize.py` (`normalize_entity`), Tabellen `entities`, `aliases`. Grenze: Abkürzungen |

---

## 7. Vergleichsanleitung NotebookLM, Perplexity, ChatGPT (macht Dorian selbst)

Ziel: Dieselbe Frage in vier Werkzeugen stellen und auf Prüfbarkeit achten, nicht auf Eleganz.

Vorgehen:
1. Eine Frage wählen und exakt gleich verwenden. Empfehlung: die Batterie-Frage aus Untersuchung 17 („Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz, Tesla und Stellantis, und welche Beteiligungen gibt es?“). Datum und Version des Werkzeugs notieren.
2. NotebookLM: die URLs, die Recherchekarte für ID 17 gelesen hat, als Quellen hochladen (damit die Basis gleich ist). Dieselbe Frage stellen. Zusätzlich die Mindmap erzeugen und mit der Karte vergleichen. [Die Quellenliste von ID 17 steht in der Tabelle `sources`, Dorian bei Bedarf Claude bitten, sie auszulesen.]
3. Perplexity: Frage ohne Quellenvorgabe, Websuche mit Quellen.
4. ChatGPT: Frage mit gutem Prompt (Rolle, Format, „nenne zu jeder Aussage die Quelle“), ohne Websuche und, falls möglich, auch mit.
5. Recherchekarte: Untersuchung 17, Karte und Antwort im Modus „Beide vergleichen“.
6. Dann die Folgefrage „Welche Autohersteller teilen sich einen Zulieferer?“ in allen vier Werkzeugen stellen.

Worauf achten:
- Quellenbezug pro Aussage: Steht hinter jeder einzelnen Aussage eine Quelle, oder nur eine Liste am Ende? Lässt sich die Stelle im Text finden?
- Erfundene Verbindungen: Stichprobe von 5 Aussagen. Steht die Verbindung in der genannten Quelle wörtlich? Zählen, wie viele nicht.
- Folgefragen: Baut die Antwort auf der vorigen auf, oder beginnt sie bei null? Bleiben Quellen gleich?
- Fehlt-Fall: Frage „Beliefert Svolt Tesla?“ stellen. Sagt das Werkzeug „nicht belegt“ oder erfindet es eine Verbindung?
- Zusätzlich notieren: Zeit bis zur Antwort, Aufwand (Klicks), Kosten, ob die Daten das Haus verlassen.

Leere Vergleichstabelle (je Werkzeug eine Zeile, Notizen und Zahlen von Dorian):

| Kriterium | NotebookLM | Perplexity | ChatGPT | Recherchekarte |
|---|---|---|---|---|
| Datum und Modell/Version | | | | gpt-5.4-nano/mini, ID 17 |
| Anzahl Aussagen mit Quelle direkt dahinter (von gesamt) | | | | |
| Stichprobe 5 Aussagen: im Beleg wörtlich gefunden | | | | |
| Erfundene oder nicht belegbare Verbindungen | | | | |
| Kennzeichnung unsicher oder unscharf | | | | |
| Fehlt-Fall „Svolt Tesla“: korrekt „nicht belegt“? | | | | |
| Folgefrage „Autohersteller teilen Zulieferer“: Qualität | | | | |
| Folgefrage baut auf Bestand auf (ja/nein) | | | | |
| Visualisierung (Mindmap / Karte) | | | | |
| Zeit bis Antwort | | | | |
| Kosten | | | | |
| Daten verlassen die EU (ja/nein/unklar) | | | | |
| Gesamteindruck, Stärke | | | | |
| Gesamteindruck, Schwäche | | | | |

Optional: openrouter oder Monica als weiteres Vergleichswerkzeug, falls Dorian sie als Kurstool zählen will [Dorian entscheiden].

---

## 8. Benötigte Screenshots

| Nr | Was | Untersuchung / Zustand |
|---|---|---|
| 1 | Gesamtansicht der Karte, Kopfzeile mit Kennzahlen | ID 17 (Batterie), `/#17`, kein Filter, Fenster breit |
| 2 | Karte gefiltert auf `liefert_an` | ID 17 |
| 3 | Belegpanel einer Kante mit Status „belegt“ (Zitat, Quelle, Abschnitt) | ID 17, [Dorian wählt Kante] |
| 4 | Belegpanel einer Kante mit Status „belegt_unscharf“ | ID 17 |
| 5 | Eine unbelegte Kante, falls sichtbar | ID 14 (hat 4 unbelegte Kanten), sonst weglassen |
| 6 | Knotenpanel mit „Weiterrecherchieren“ | ID 17, ein Unternehmensknoten |
| 7 | Folgefrage „Beide vergleichen“: RAG und Graph nebeneinander mit [K]- und [A]-Verweisen | ID 17, Frage „Welche Autohersteller teilen sich einen Zulieferer?“ |
| 8 | Antwort mit Fehlt-Satz | ID 17, „Beliefert Svolt Tesla?“ |
| 9 | Kostenanzeige nach Zweck und Modell | beliebig, am besten nach den Folgefragen |
| 10 | Dichte Karte als Größenvergleich | ID 8 (TSMC, 104 Kanten) |
| 11 | Kamerasensoren, ehrlicher Blick auf Relevanz | ID 14, `/#14` |
| 12 | Liste aller Untersuchungen | Liste der Untersuchungen, Importkopien (ID 2, 10, 11, 13, 15, 16) vor dem Screenshot ggf. beachten |
| 13 | Widerspruchsmarkierung (rote Kanten), falls vorhanden | [Dorian prüfen, in welcher Untersuchung Widersprüche auftreten] |
| 14 | Architektur-Diagramm (Recherche-Pipeline) | gerendert aus `docs/architektur.md` (Mermaid) |
| 15 | Prompt-Versionslog als Tabellenausschnitt | `docs/prompts.md` |
| 16 | Vorher/Nachher der Suche: ID 9 (6 Kanten) gegen ID 14 (50 Kanten) | beide Karten nebeneinander |
| 17 | NotebookLM Antwort und Mindmap | Dorians Vergleich, gleiche Frage |
| 18 | Perplexity Antwort mit Quellen | Dorians Vergleich |
| 19 | ChatGPT Antwort | Dorians Vergleich |
| 20 | Claude Code beim Bauen (Unteragenten) | [Dorian ergänzen, geeigneter Verlauf] |

## Nachtrag 05.10.: neue Messungen für Leitfrage und Reflexion
- **Leitfrage, Daten:** `docs/eval_uebersicht.md` (3 Themen, 15 Fragen je Modus). Graph half bei Zeitbezug (früher gegen heute) und bei Bestandsfragen über mehrere Quellen; bei Einzelfakten und fehlender Beziehung gleiche Qualität bei rund dreifachem Kontext. Echte Mehrstationen-Pfade bildete keine Antwort. Selbstbewertung durch KI: RAG 6 korrekt, 7 teilweise, 2 falsch; Graph 6 / 9 / 0.
- **Was das Gate garantiert und was nicht:** `docs/qualitaet.md`. Ein KI-Richter fand bei Kanten mit Status „belegt“ 64 % inhaltlich getragen, bei „belegt_unscharf“ 0 von 11. Das Gate schließt erfundene Zitate aus, Fehldeutungen (Konjunktiv als Tatsache, „entwickelt“ als „produziert“, Richtung) nicht. Folie „Automation Bias“: die grüne Kante heißt „Zitat existiert“, nicht „Aussage stimmt“.
- **Modellvergleich nano gegen mini (Extraktion):** mini rund 4-mal so teuer, Gate-Quote 100 % statt 95 %, inhaltlicher Gewinn nicht gemessen. Entscheidung für nano begründbar.
- **Prompt V4 (verworfen):** mehr Regeln gegen Spekulation verschlechterten nano messbar (30 % statt 64 % getragen). Lehre für die Prompting-Folie: bei kleinen Modellen ist mehr Regeltext nicht automatisch besser, jede Änderung messen.
- **Belastungsproben:** `docs/smoke.md` (englische Frage, nur eigene URLs, 1 Quelle, Frage ohne Unternehmensbezug).
- **Deployment-Anleitung:** `docs/deployment.md`.

