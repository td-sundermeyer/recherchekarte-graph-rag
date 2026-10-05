# Präsentation: Materialsammlung

Zweck: Rohmaterial für Dorians Gamma-Folien (ca. 20 Minuten, Abschlussprojekt Modul „KI-Analyst“, Präsentation Fr 09.10.2026). Stand 05.10.2026 abends. Alle Zahlen stammen aus `data/recherche.db` (nur lesend ausgewertet) oder aus den genannten Dateien. Wo Daten fehlen, steht „[Dorian ergänzen]“.

Begriffsdisziplin für alle Folien: „graphgestützte RAG“ (nicht „Microsoft GraphRAG“), kein „eigenes Modell trainiert“, die App ist eine Pipeline und kein Agent. Claude Code mit Unteragenten darf beim BAUEN so heißen.

**Kernbotschaft:** Aus vielen Quellen eine belegte, zusammenhängende Karte, die auch indirekte Verbindungen zeigt.

Problemstellung: KI-Recherche liefert schnelle Antworten, aber man kann nicht nachprüfen, welche Verbindung auf welcher Quelle beruht. Jede Folgefrage beginnt bei null, und wer wissen will, wie zwei Firmen über Dritte zusammenhängen, bekommt „keine direkte Beziehung“.

Leitfrage: Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG-Suche, und wann ist sie nur zusätzlicher Aufwand?

Roter Faden: Projekt 1 (Bewerbungsassistent, Make) und Projekt 2 (PROVENANCE, n8n) folgen „keine Aussage ohne Beleg“. Dieses Projekt überträgt das auf Recherche, als eigener Code. App live unter https://recherche.td-sundermeyer.de (Basic Auth, Zugangsdaten nur bei Dorian).

Demo-Thema (Empfehlung): Batteriezellen. Frage „Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?“ Lokal Untersuchung 28 (erweitert), Direktlink `http://127.0.0.1:8000/#28`.

---

## 1. Foliengliederung (12 Folien, ca. 20 Minuten)

| Nr | Folie | Inhalt | Min |
|---|---|---|---|
| 1 | Titel | Recherchekarte: aus vielen Quellen eine belegte, zusammenhängende Karte. Name, Modul, Datum | 0:30 |
| 2 | Problem, Leitfrage, roter Faden | KI-Antworten sind schnell, aber nicht prüfbar, und zeigen keine indirekten Verbindungen. Leitfrage. Projekt 1 (Make), 2 (n8n), 3 (eigener Code): „keine Aussage ohne Beleg“ | 1:30 |
| 3 | Lösung in einem Bild | Frage, Suche, Seiten, Abschnitte, Extraktion mit Zitat, Gate, Zusammenführen der Entitäten, Karte, Folgefragen und Pfade. Screenshot `01_uebersicht_batterie.png`, Diagramme aus `docs/architektur.md` | 1:30 |
| 4 | Werkzeuge und Fachbegriffe | Claude (Konzept), Claude Code mit Unteragenten (Bauen), NotebookLM, Perplexity, ChatGPT (Baselines), Gamma. Dazu RAG, Embedding, Structured Output, Halluzination und das Evidenz-Gate als Gegenmittel (Beispiel „CATL sonstiges Volkswagen“ ohne CATL im Zitat). Zuordnung zu den Kursbereichen: [Dorian ergänzen] | 1:30 |
| 5 | Prompting | Alle Versionen kurz: Extraktion V1 bis V3 (V4 verworfen), Antwort A-V1 bis A-V4, Suche S-V1 bis S-V3, Zusammenführung R-V1 und R-V2 (Abschnitt 3) | 2:00 |
| 6 | Entitätsauflösung als Schlüssel für Vernetzung | Gleiche Firma unter vier Namen zerreißt die Karte. Regeln plus KI-Zusammenführung, Zahlen zur Vernetzung (Abschnitt 2) | 1:30 |
| 7 | Live-Demo | 4 Minuten, Drehbuch in Abschnitt 4 | 4:00 |
| 8 | Ergebnis: RAG gegen Graph und Baselines | Auswertung `docs/eval_v2.md` je Fragetyp, Pfade bei „BMW und Volkswagen“. Eine Zeile zum Vergleich mit NotebookLM, Perplexity, ChatGPT (Abschnitt 7) | 2:00 |
| 9 | Biases und Grenzen | Selection Bias (Nachrichtensuche), Confirmation Bias, Automation Bias. Grenzen: Extraktion übersieht Kanten, Gate prüft Zitat statt Bedeutung, KI-Richter (Abschnitt 5) | 1:30 |
| 10 | Betriebliche Anwendung und Weiterentwicklung | Lieferantenrisiko, Wettbewerbsanalyse, Due Diligence. Danach: Auswertung durch Menschen, lokale Modelle, Kantenvorschläge | 1:30 |
| 11 | Fünf Ebenen und KI-Kompass | Modell, Plattform, Werkzeug, Infrastruktur. Ausdrücklich Pipeline, kein Agent. Datenschutzampel grün, EU-Server gegen US-API offen benannt | 1:00 |
| 12 | Lernentwicklung und Fazit | Eigene Reflexion von Dorian, Antwort auf die Leitfrage, Einordnung ins KI-Umfeld | 1:30 |

Summe: 20 Minuten. [Dorian beim Üben mit Stoppuhr prüfen, die Minuten sind Schätzungen.]

**15 Minuten:** Folie 4 und 11 zu einer verbinden, Folie 6 auf einen Satz in Folie 3 ziehen, Folie 10 auf einen Satz in Folie 12, Demo auf 3 Minuten (Schritte 1 bis 4), Prompting auf 1 Minute (nur Extraktion V1 gegen V3 und Antwort A-V2 gegen A-V4).

**30 Minuten:** Dazu: Folie zum Gate im Detail (Ablauf in 7 Schritten, `README.md`), beide Architektur-Diagramme, Kosten und Kostenbremse, die sechs Fragen aus `docs/eval_v2.md` einzeln, Qualitätsmessung mit KI-Richter (`docs/qualitaet.md`), Demo auf 8 Minuten mit zweitem Thema (Untersuchung 29, Bildsensoren).

---

## 2. Kennzahlen mit Herkunft

Hinweis zur Zählung: `n_belegt` und `n_unscharf` in `stats_json` zählen Belege (Zeilen in `evidence`), nicht Kanten. Eine Kante kann mehrere Belege haben, deshalb ist die Summe größer als die Kantenzahl (Untersuchung 28: 110 plus 35 Belege, 112 Kanten). Die Tabelle trennt beides. Kanten zählen nach Gesamtstatus (bester Beleg).

### Demo-Thema Batterie (aktuelle Pipeline)

| Kennzahl | Untersuchung 28 (erweitert) | Untersuchung 30 (neu, gleiche Quellen, neue Pipeline) |
|---|---|---|
| Angefragte Quellen | 15, dazu Erweiterung | 15 |
| Quellen gelesen | 23 (nach Erweiterung 23 von 33 in der Oberfläche) | 15 |
| Kanten | 112 (91 belegt, 20 unscharf, 1 unbelegt) | 110 (76 belegt, 32 unscharf, 2 unbelegt) |
| Entitäten | 148 | 129 |
| Gate-Zitatquote (Belege nicht unbelegt) | 0,98 | 0,977 |
| Komponenten (nicht verbundene Teilnetze) | 8 | 3 |
| Anteil im größten Netz („Vernetzung“) | 78 % | 91 % |
| Kosten | 6,52 Cent (0,0652 USD, Start plus Erweiterung) | 4,81 Cent (0,0481 USD) |
| Laufzeit | 88,0 s (Start plus Erweiterung) | 47,5 s |
| Häufigste Prädikate (28) | `liefert_an` 34, `kooperiert_mit` 24, `besitzt_beteiligung` 15 | |

Herkunft: Tabellen `investigations` (stats_json, cost_usd, runtime_s), `relations`, `evidence`, `entities` in `data/recherche.db`. Zählung der Kanten ohne verworfene.

Weitere Untersuchungen derselben Pipeline: Bildsensoren (ID 29): 60 Kanten, 89 Entitäten, 4 Komponenten, 86,3 % im größten Netz, 2,64 Cent, 44,8 s.

### Vernetzung: vorher und nachher

| Messung | Komponenten | größtes Netz | Herkunft |
|---|---|---|---|
| Untersuchung 28 vor der Zusammenführung | 9 | 72,7 % | `docs/fehler.md` |
| Untersuchung 28 nach der Zusammenführung (nur Regeln und KI, gleiche Daten) | 7 | 75,7 % | `docs/fehler.md` |
| Untersuchung 30 (gleiche Quellen, neue Pipeline) | 3 | 91 % | DB |
| Untersuchung 28 nach Erweiterung | 8 | 78 % | DB |

Ehrlich eingeordnet: Die reine Zusammenführung bewegt die Zahl wenig (72,7 auf 75,7 Prozent, 11 Zusammenführungen). Der Sprung auf 91 Prozent in Untersuchung 30 kommt aus einem neuen Lauf mit nicht deterministischer Extraktion, die Ursache ist nicht sauber getrennt. Die Erweiterung vergrößert die Karte (92 auf 112 Kanten, 29 neue Knoten), lässt aber auch neue Inseln entstehen (8 Komponenten). Fehlende Verbindungen kommen auch daher, dass Quellen nichts voneinander wissen. Vorfilter 3 gegen 5 Abschnitte je Quelle: 3 bleibt (110 Kanten, 3 Komponenten, 91 % gegen 126 Kanten, 9 Komponenten, 80 %, `docs/fehler.md`).

### Frühere Läufe (Suchverbesserung S-V2, Prompt V3, 20 Quellen, Stand 04.10.)

| Kennzahl | Kamerasensoren (ID 14) | Batterie (ID 17) | TSMC (ID 8) |
|---|---|---|---|
| Quellen gelesen | 13 | 13 | 12 |
| Kanten | 50 | 43 | 104 |
| Gate-Quote | 0,902 | 1,000 | 1,000 |
| Kosten | 2,49 Cent | 1,98 Cent | 3,58 Cent |
| Laufzeit | 34,0 s | 27,9 s | 45,2 s |

Auffälligkeit zum ehrlichen Berichten (ID 14): 32 der 50 Kanten sind `nutzt_technologie`, nur 1 ist `liefert_an`. Die Karte beantwortet „Wer liefert Sensoren?“ nur schwach.

Vorher/Nachher der Suche (Herkunft: DB, `docs/prompts.md`): Kamerasensoren 6 Kanten (ID 9) auf 50 (ID 14), Batterie 26 (ID 7) auf 43 (ID 17), TSMC mit wörtlicher Frage 0 Kanten (ID 3, 7 von 8 Quellen Duden-Seiten) auf 45 (ID 5).

### Folgefragen RAG gegen Graph

| Kennzahl | RAG | Graph | Herkunft |
|---|---|---|---|
| Mittel Kosten je Frage (6 Fragen, Untersuchung 28, A-V4) | 0,54 Cent | 0,85 Cent | `docs/eval_v2.md` |
| Mittel Latenz | 3,1 s | 3,5 s | `docs/eval_v2.md` |
| Mittel Kontexte | 8,0 | 30,0 | `docs/eval_v2.md` |
| Mittel Eingabetokens | 5188 | 8961 | `docs/eval_v2.md` |
| Selbstbewertung der KI | 3 korrekt, 2 teilweise, 1 falsch | 4 korrekt, 2 teilweise, 0 falsch | `docs/eval_v2.md` |
| Frühere Auswertung (15 Fragen, A-V2, Mittel Kosten) | 0,55 Cent | 0,57 Cent | `docs/eval_uebersicht.md` |

Der Graph ist mit Pfadkontext also etwa das 1,6-Fache teurer als RAG, bei etwa dem 3,7-fachen Kontext. Das ist ein Unterschied zur früheren Auswertung (praktisch gleiche Kosten). Ursache nicht geprüft, plausible Annahme: längere Antwortprompts mit Pfadblock und mehr Kanten.

### Entwicklungskosten und Umfang

| Kennzahl | Wert | Herkunft |
|---|---|---|
| Gesamtkosten Modellaufrufe | 1,041 USD (ca. 1,04 USD) bei 1077 Aufrufen, 0 Fehlern | `llm_calls`, 04.10.2026 18:14 bis 05.10.2026 12:04 UTC |
| Nach Modell | gpt-5.4-mini 0,600 USD (255 Aufrufe), gpt-5.4-nano 0,433 USD (621), Embeddings 0,008 USD (201) | `llm_calls` |
| Nach Zweck | Extraktion 0,490, Antworten Graph 0,257, Antworten RAG 0,176, KI-Richter 0,098, Embeddings 0,008, Zusammenführung 0,007, Entitätsrückfall 0,003, Suchanfragen 0,002 USD | `llm_calls`, `purpose` |
| Tests | 155 bestanden (pytest), dazu 14 Klickschritte im E2E-Test (Edge, laufen nur mit `E2E=1`, im normalen Lauf übersprungen) | `pytest -q` vom 05.10.2026: „155 passed, 14 skipped“ |
| Kostenbremsen | 0,25 USD je Untersuchung, 0,05 USD je Folgefrage, 5,0 USD global | `README.md`, `app/pricing.py` |

Nicht in `llm_calls`: einzelne frühe CLI-Läufe ohne DB (wenige Cent, laut `HANDOFF.md`) und die Kosten von Claude (Konzept, Bauen mit Claude Code). [Dorian ergänzen, falls er das Abo oder den Verbrauch nennen will.] Die Zahl 1,04 USD ist deutlich über den früheren Ständen (0,26 USD am 04.10., 0,63 USD am 05.10. mittags), weil seitdem Auswertungen, Qualitätsmessungen, Zusammenführung, Erweiterungen und Tests dazugekommen sind.

---

## 3. Prompting: Vorher/Nachher (Herkunft: `docs/prompts.md`, Zahlen aus der DB)

Folienidee: je Version eine Karte mit „Problem“, „Änderung im Prompt“, „Zahl danach“. Auf der Folie nur eine Zeile je Version, Details im Backup.

### Extraktion

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| V1 | Ausgangsbasis. 29 Kanten, alle „belegt“, aber 7 aus Aufzählungen („Die Platzhirsche heißen CATL und LG Chem“ als `sonstiges`), `produziert` statt `liefert_an` bei „Zellen für BMW“, Zitate ohne eine der beiden Entitäten | Erste Fassung: nur explizite Beziehungen, wörtliches Zitat, feste Prädikate | Basis: 29 Kanten, 7 Aufzählungskanten |
| V2 | siehe V1 | Gemeinsame Nennung ist keine Beziehung. Zitat muss beide Namen enthalten. Prädikate mit Richtung und Beispiel | 21 Kanten, 17 belegt, 5 unscharf, 0 Aufzählungskanten, Kosten gleich (0,71 Cent) |
| V3 (aktiv) | „VW gründete 2022 Power-Co“ als historisch gelesen, Mutter und Tochter vertauscht | Zeitbezug heißt: besteht die Beziehung noch. Richtungsbeispiel für `gehoert_zu` | 2 von 2 Läufen auf demselben Abschnitt korrekt, 0,14 bis 0,16 Cent je Abschnitt |
| V4 (verworfen) | KI-Richter: bei `belegt` nur 64 % inhaltlich getragen | V3 plus Regeln gegen Spekulation und für Richtungsprüfung | Gemessen schlechter: 30 % statt 64 % getragen. Lehre: bei kleinen Modellen ist mehr Regeltext nicht automatisch besser, jede Änderung messen (`docs/qualitaet.md`) |

Hinweis: Die Zahl 29 Kanten (V1) steht nur in `prompts.md`, nicht in der heutigen DB.

### Antwort

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| A-V1 | Fehlt-Satz pauschal an Antworten mit Treffern angehängt, am Ende Angebote | Guardrails: nur Kontext, Verweise [K] und [A], fester Fehlt-Satz | Basis |
| A-V2 | siehe oben | Fehlt-Satz nur bei Fehlen, keine Einleitung, keine Angebote | „Welche Zellhersteller beliefern BMW und Stellantis?“: RAG 2 Lieferbeziehungen, Graph 6, beide ohne falschen Anhängsatz |
| A-V3 und A-V3.1 | Dorians Live-Test: V2 listete Merkmale nach Quellen, beantwortete die Frage nicht direkt, verschwieg Lücken, zu viel Kontext (42) | Fester Aufbau Kurzantwort, Belege, Nicht belegt, höchstens 5 Belege, ca. 130 Wörter, Graph-Kontext gedeckelt (20 Kanten, 8 Abschnitte) | Gegenprobe an 3 Fragen: Stärken bleiben, 16 bis 28 Kontexte, 0,7 bis 0,9 Cent |
| A-V4 (aktiv) | Graph-Modus ignorierte indirekte Verbindungen oder stellte sie als direkte dar | Pfadregel: Kette „A → B → C“ in der Kurzantwort, jede Station mit Verweis, Pfeil nur Leserichtung | BMW und Volkswagen: RAG „keine direkte Beziehung“, Graph zwei belegte Pfade über CATL und Samsung SDI. Erste Fassung las die Richtung falsch, daher der Zusatz. Tesla und EVE Energy: RAG fand den direkten Vertrag, den die Extraktion nicht als Kante hatte, Pfade ersetzen RAG nicht |

### Suchanfragen

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| S-V1 | Wörtliche Frage als Suchbegriff lieferte Duden-Seiten, TSMC 0 Kanten | 3 Stichwortanfragen, Namen der Frage behalten, keine ergänzen | TSMC 0 auf 45 Kanten. Schwäche: Modell ergänzte Namen |
| S-V2 | Lange Anfragen, Baumärkte und Preisvergleiche als Quellen | 4 Anfragen mit 2 bis 4 Wörtern, Platzhalter statt Beispielnamen, Code streicht ergänzte Namen, News-Kategorie zuerst, Junk-Domains gefiltert | Kamerasensoren 6 auf 50 Kanten, Batterie 26 auf 43 |
| S-V3 (aktiv) | Unscharfe Frage lieferte fast nur Testberichte | Jede Anfrage mit Beziehungswort und dem Gegenstand der Frage, Vergleichstest-URLs gefiltert | „Sony und Fujifilm“: jetzt Beziehungen (Tamron liefert an Fujifilm). Zulieferer-Frage: 10 von 10 Quellen thematisch passend, 42 Kanten, 1,7 Cent |

Lehre für die Folie (aus `fehler.md`): Ein Namensfilter über Großschreibung traf auch deutsche Substantive („Belieferung“). Das kleine Modell übernahm Beispielnamen aus dem Prompt. Prompt und Code müssen zusammenarbeiten, ein Prompt allein reicht nicht.

### Zusammenführung der Entitäten

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| R-V1 | Karte zerfiel in Inseln („VW“, „Volkswagen“, „Volkswagen-Konzern“) | Namen derselben Organisation gruppieren, nicht Mutter und Tochter, im Zweifel nicht | Test 28: 6 Zusammenführungen, SEAT und SEAT/CUPRA fälschlich zusammengefasst, Gotion und Sunwoda blieben getrennt |
| R-V2 (aktiv) | siehe oben | Artikel und generische Firmenwörter sind Varianten, paarweise vergleichen, Geschäftseinheiten und verschiedene Produkte nicht zusammenfassen | 28: 132 auf 121 Entitäten, 29: 93 auf 89, 0,1 Cent je Untersuchung, drei Läufe ohne falsche Gruppe. Beispielnamen stammen aus den Testdaten, Wirkung auf fremde Themen ungeprüft |

---

## 4. Demo-Drehbuch (4 bis 5 Minuten, live)

Vorbereitung vor dem Vortrag (nicht auf der Bühne):
1. Live-Adresse https://recherche.td-sundermeyer.de öffnen und einloggen (Zugangsdaten nur bei Dorian). Prüfen, ob Untersuchung 28 dort liegt. Falls nicht: Export und Import (Rückfall unten).
2. Lokal als zweiter Weg: `.venv\Scripts\python -m uvicorn app.main:app --port 8000`, Direktlink `http://127.0.0.1:8000/#28`. Browserfenster breit (1920 Pixel), Knotenbeschriftungen lesbar.
3. Export für den Rückfall neu erstellen, weil die Dateien in `demo/` noch aus der Zeit vor Suche S-V3 und Zusammenführung stammen: `.venv\Scripts\python -m app.cli export 28 demo/demo_batterie.json`. `demo/README.md` müsste dann angepasst werden. [Hinweis, nicht von mir geändert.]
4. Die Frage „Wie hängen BMW und Volkswagen zusammen?“ einmal vorher stellen (Kosten ca. 0,5 bis 0,9 Cent je Modus).

| Schritt | Min | Aktion | Sagen |
|---|---|---|---|
| 1 | 0:40 | „+ Neue Recherche“, Batterie-Frage eintragen (Tipp zeigen: nach Beziehungen fragen), 10 Quellen, starten. Nicht auf das Ergebnis warten, sondern währenddessen die Schritte der Pipeline erklären, danach in Untersuchung 28 wechseln | Eine Recherche dauert 30 bis 90 s und kostet 2 bis 7 Cent. Das Ergebnis liegt schon fertig vor. Screenshot `06_neue_recherche.png` als Rückfall |
| 2 | 0:40 | Karte von Untersuchung 28, Kachel „Vernetzung 78 %“, rechts „Zentrale Akteure“ (CATL 18 Verbindungen, Tesla 13), Schritt-Chips „Start“ und „+ Erweiterung“ | 112 Kanten, 148 Entitäten. Gleiche Firma unter mehreren Namen wird zusammengeführt, sonst zerfällt die Karte. Zentrale Akteure sind die Firmen, über die die meisten Wege laufen |
| 3 | 0:40 | Kante CATL liefert an BMW anklicken, Belegpanel | Wörtliches Zitat, Quelle, Abschnitt, Gate-Status „belegt“. Das heißt „Zitat steht in der Quelle“, nicht „Aussage stimmt“ |
| 4 | 1:00 | Tab Fragen, Modus „Vergleich“, „Wie hängen BMW und Volkswagen zusammen?“ | RAG: „keine direkte Beziehung“. Graph: zwei belegte Umwege (BMW ← CATL → Volkswagen, BMW ← Samsung SDI → Volkswagen). „Auf Karte zeigen“: die Antwort wird auf der Karte hervorgehoben. Bei Samsung SDI trägt ein Beleg nur eine frühere Lieferung an BMW (ehrlich nennen) |
| 5 | 0:30 | „Verbindung finden“: Von BMW nach Volkswagen. Danach Paar ohne Pfad (Tesla und GM) | Pfade gibt es nur, wo die Extraktion Kanten fand. „Keine Verbindung in der Karte“ heißt nicht „keine Verbindung in der Welt“ (im Text steht GM importiert CATL-Zellen) |
| 6 | 0:30 | Knoten wählen, „Weiterrecherchieren“, im Dialog „Zur Karte hinzufügen“ zeigen, nicht starten (oder nur starten, wenn Zeit bleibt, Kosten 1 bis 4 Cent). Alternativ Schritt-Chip „+ Erweiterung“ anklicken, neue Kanten sind hervorgehoben | Eine Karte wächst, statt jede Frage neu zu beginnen. Screenshot `07_erweitert.png` |

Kürzen auf 3 Minuten: Schritte 1 bis 4 (Schritt 1 auf 20 Sekunden).

Folgefragen (vorher ausprobieren, Antwort kann abweichen, Ergebnisse siehe `docs/eval_v2.md`):
- „Wie hängen BMW und Volkswagen zusammen?“ (Pfade, Kernfrage der Demo).
- „Welche Zellhersteller beliefern sowohl BMW als auch Mercedes-Benz?“ (beide Modi richtig, Graph zeigt zusätzlich einen belegten, aber unpassenden Pfad über IONCHI).
- Fehlt-Fall: „Gibt es eine Verbindung zwischen Tesla und GM?“ (beide Modi: keine belegte Beziehung).
- Nicht live zeigen: „Welche Zellhersteller haben Tesla früher beliefert und welche liefern heute?“ In Untersuchung 28 machen beide Modi Fehler in der Zeitzuordnung.

Rückfall bei Netzproblemen:
- Karte, Belegpanel, Filter und Pfadsuche laufen ohne API. Nur Folgefragen und neue Recherchen brauchen die OpenAI-API und SearXNG.
- Folgefrage fällt aus: Screenshots `03_antwort_auf_karte.png` und `05_vergleich.png` zeigen.
- Live-Seite nicht erreichbar: lokal starten (siehe oben) oder JSON importieren („JSON importieren“ unten links oder `.venv\Scripts\python -m app.cli import demo/demo_batterie.json`).
- Keine neue Recherche ohne Netz starten.

---

## 5. Reflexion

### Chancen
- Prüfbarkeit statt Vertrauen: jede der 112 Kanten in Untersuchung 28 hängt an einem wörtlichen Zitat mit Quelle und Abschnitt.
- Das Gate ist eine reine Funktion ohne Modell, mit Tests (`tests/test_gate.py`, 14 Tests). Es fand reale Fehler (siehe unten).
- Indirekte Verbindungen: Wo RAG „keine direkte Beziehung“ sagt, zeigt der Graph zwei belegte Umwege (BMW und Volkswagen). Entscheidend ist die Entitätsauflösung: Erst wenn „VW“, „Volkswagen“ und „Volkswagen-Konzern“ ein Knoten sind, gibt es überhaupt Pfade und ein zusammenhängendes Netz.
- Die Karte wächst: Erweitern hängt Quellen, Knoten und Kanten an (92 auf 112 Kanten, 29 neue Knoten), Folgefragen bauen auf dem Bestand auf.
- Kosten sind klein: 2 bis 7 Cent je Untersuchung, 0,5 bis 0,9 Cent je Folgefrage, 1,04 USD für die gesamte Entwicklung.

### Entitätsauflösung als Schlüssel für Vernetzung
Dieselbe Firma erschien unter mehreren Namen („Volkswagen Aktiengesellschaft“, „VW“, „Bayerische Motoren Werke Aktiengesellschaft (BMW)“ und „BMW“). Ohne Zusammenführung gibt es Inseln, und Pfade zwischen Firmen bleiben unsichtbar. Lösung: erst Regeln (Rechtsformen, Klammer-Abkürzungen, Alias), dann ein kleines Modell für Kürzel und Sprachvarianten (ca. 0,1 Cent je Untersuchung), alles in einer Transaktion nach jeder Recherche und Erweiterung. Ehrlich: Der Effekt auf die Vernetzung ist bei den Testdaten klein (72,7 auf 75,7 Prozent), die Inseln entstehen vor allem, weil Quellen nichts voneinander wissen, dagegen hilft Erweitern. Falsche Zusammenführungen traten beim Testen auf (SEAT und SEAT/CUPRA, drei ProLogium-Technologien) und wurden durch Promptänderung behoben, die Beispiele stammen aus den Testdaten.

### Grenzen (konkrete Beispiele)

| Grenze | Beispiel | Herkunft |
|---|---|---|
| Extraktion übersieht Kanten | Tesla und EVE Energy: der direkte Vertrag steht im Text (A568), die Karte hat keine Kante, RAG fand ihn, der Graph nicht. Tesla und GM: im Text über CATL verbunden, in der Karte nicht, deshalb kein Pfad. „Keine Verbindung in der Karte“ ist nicht „keine Verbindung“ | `docs/prompts.md` A-V4, `docs/eval_v2.md` Frage 4 |
| Gate prüft Zitat im Abschnitt, nicht Bedeutung | „belegt“ ist kein Wahrheitsbeweis. KI-Richter: bei `belegt` 64 % inhaltlich getragen, bei `belegt_unscharf` 0 von 11. Fehldeutungen (Konjunktiv als Tatsache, „entwickelt“ als „produziert“, Richtung) laufen durch | `docs/qualitaet.md` |
| Gate-Lücke war real | „CATL sonstiges Volkswagen“ war belegt, obwohl CATL nicht im Zitat stand. Verschärfung: Entitäten nur im Abschnitt ergeben höchstens `belegt_unscharf` | `docs/fehler.md` |
| Selection Bias der Nachrichtensuche | Die Suche nimmt zuerst die News-Kategorie. Die Karte bildet ab, was Nachrichten über die Namen der Frage schreiben, nicht die Wirklichkeit. Das Modell schrieb „TSMC major customers Apple Nvidia AMD“, obwohl die Frage keine Kunden nannte. Namen werden im Code gestrichen, ein Rest bleibt | `docs/fehler.md`, `docs/prompts.md` S-V2 |
| KI-Richter und Selbstbewertung | Die Qualitätsmessung und die Auswertung RAG gegen Graph bewertet eine KI, nur stichprobenartig von Hand gegengeprüft (der Richter widersprach bei Nachprüfung in ca. 18 % der Fälle). Sechs Fragen je Modus sind keine Statistik | `docs/qualitaet.md`, `docs/eval_v2.md` |
| Fehler wandern in Antworten | Zeitbezug „unklar“ wird im Graph-Modus als „unscharf belegt“ gemeldet (Fragen 1 und 2). „Früher gegen heute“ (Tesla) macht in beiden Modi Fehler, weil in Untersuchung 28 keine `historisch`-Kante zu Tesla existiert | `docs/eval_v2.md` Frage 5 |
| Pfade ohne Fragebezug | Bei Frage 6 liefert die Pfadsuche sechs Pfade, alle unpassend (Tesla ← CATL → Mercedes-Benz). Das Modell ignoriert sie, sie kosten aber Kontext | `docs/eval_v2.md` Frage 6 |
| Suche scheitert still | Wörtliche Frage ergab 0 Kanten (Duden-Seiten). Gefixt, aber Relevanz ist nicht garantiert (Kamerasensoren: 32 von 50 Kanten `nutzt_technologie`) | `docs/fehler.md`, DB ID 14 |
| Datenbasis klein | Nur öffentliche Quellen, keine PDFs, keine Seiten hinter Login, höchstens 8 Abschnitte je Quelle, davon 3 an die Extraktion (5 statt 3 gemessen und verworfen) | `README.md`, `docs/fehler.md` |
| Kleine Modelle irren bei API-Details | Unteragent (Haiku) nannte falschen Parameter für Structured Outputs, am echten Aufruf geprüft | `docs/fehler.md` |
| Unteragent mit zu viel Rechten | Beendete per `taskkill` alle `python.exe`. Regel in `AGENTS.md`: Server nur über den Port beenden | `docs/fehler.md` |
| Datenschutz | Server in der EU (Hetzner), aber Abschnitte und Fragen gehen an die OpenAI-API (USA). Deshalb nur öffentliche Quellen | `README.md` |

### Betriebliche Anwendung (Szenarien, [Dorian bewertet Realitätsnähe])
1. Lieferantenrisiko: Wer beliefert wen, wo teilen sich Kunden einen Zulieferer, welche Verbindung läuft nur über einen einzigen Dritten (Pfadsuche), welche Kante ist nur unscharf belegt? Einkauf prüft Zitate statt Fließtext.
2. Wettbewerbsanalyse: Konkurrenz, Kooperationen und genutzte Technologien eines Unternehmens (TSMC, ID 8: 104 Kanten, Prädikate `konkurriert_mit`, `nutzt_technologie`).
3. Due Diligence: Beteiligungen und Konzernstruktur (Batterie-Frage mit Beteiligungen, ID 28: 15 Kanten `besitzt_beteiligung`). Hier gilt verschärft: nur öffentliche Quellen, keine vertraulichen Dokumente in der US-API. Für vertrauliche Daten wäre ein lokales oder EU-gehostetes Modell nötig [Dorian prüfen, nicht umgesetzt].

Voraussetzung in jedem Fall: Mensch bestätigt oder verwirft Kanten (Automation Bias begrenzen). Der Wert für den Betrieb liegt in der Zeit bis zur ersten prüfbaren Übersicht, nicht darin, dass die Karte vollständig wäre.

### Weiterentwicklung (aus `HANDOFF.md` „Später“ und Bauplan „nach dem Kurs“)
- Erledigt seit dem ersten Stand: Abkürzungen und Schreibweisen zusammenführen, Deployment, echte Pfade in Antworten, Erweitern einer Karte.
- Typzuordnung des Modells stabilisieren.
- Kanten, die im Text stehen und der Extraktion fehlen, gezielt nachziehen (z. B. zweiter Durchgang für Paare ohne Pfad).
- Größere Auswertung: mehr Fragen, mehrere Läufe, Bewertung durch Menschen statt KI.
- Untersuchungen in der Oberfläche löschen.
- Weitere Punkte aus dem Bauplan: [Dorian ergänzen, der Bauplan wurde für dieses Dokument nicht gelesen].

### Lernentwicklung (Platzhalter, nicht von mir ausgefüllt)
Leitfragen für Dorian:
- Was konnte ich vor Projekt 1 (Make) nicht, was kann ich jetzt?
- Was war der Unterschied zwischen Make, n8n und eigenem Code beim Bauen? Wo war Claude Code schneller, wo musste ich eingreifen?
- Welcher Fehler hat mich am meisten überrascht (Gate-Lücke, Suchanfragen, Unteragent, Namensvarianten)?
- Was würde ich beim nächsten Mal zuerst prüfen, bevor ich einem Modell vertraue?
- Welche Fachbegriffe habe ich erst durch das Bauen wirklich verstanden?
- [Dorian ergänzen]

### Einordnung ins KI-Umfeld
- Fünf Ebenen: Modell (gpt-5.4-nano und gpt-5.4-mini, Embeddings text-embedding-3-small), Plattform (OpenAI Responses API), Werkzeug (Recherchekarte), Infrastruktur (Hetzner, Coolify, SearXNG, SQLite). Ausdrücklich kein Agent: feste Schritte, keine Werkzeugauswahl durch ein Modell, reproduzierbar und günstiger.
- Graphgestützte RAG hier als einfache Variante (Kanten-Nachbarschaft, Pfade, Abschnitte), keine Umsetzung von Microsoft GraphRAG (keine Community-Zusammenfassungen).
- Kein Modell trainiert, nur Prompts, Schemas und Code.
- KI-Kompass auf das eigene Werkzeug: [Dorian ergänzen, die Dimensionen des Kurses einsetzen und bewerten].
- Datenschutzampel: grün, weil nur öffentliche Quellen. Offen benannt: Server in der EU, Modellaufrufe an die US-API.
- Konkurrenz und Alternativen: NotebookLM (Quellen-RAG und Mindmap), Perplexity (Websuche mit Quellen), ChatGPT. Eigener Mehrwert hier: Zitatprüfung durch das Gate, Kantenentscheidung durch den Menschen, zusammenhängende Karte mit Pfaden. Ob das für Nutzer relevant ist, zeigt erst der Vergleich in Abschnitt 7.

### Antwort auf die Leitfrage (Stand 05.10., nach Dorians Vergleich anpassen)
Graphgestützte Suche hilft bei Fragen, die eine Verbindung über mehrere Stationen verlangen (BMW und Volkswagen: zwei belegte Umwege, RAG nur „keine direkte Beziehung“) und bei Bestandsfragen über mehrere Quellen (mehr gedeckte Beteiligungen). Sie hilft nicht bei Einzelfakten und beim Fehlt-Fall (gleiche Qualität, etwa 1,6-fache Kosten, 3,7-facher Kontext). Wo die Extraktion Kanten übersieht oder den Zeitbezug falsch setzt, liefert sie nicht mehr als RAG und übernimmt die Fehler. Pfade ersetzen RAG nicht (Tesla und EVE Energy). Zusätzlicher Aufwand: Extraktion, Gate und Zusammenführung kosten bei jeder Untersuchung Zeit und Geld (28: 6,5 Cent, 88 s) und die Qualität hängt an der Suche. Belegt durch 6 Fragen je Modus plus 15 frühere (`docs/eval_v2.md`, `docs/eval_uebersicht.md`), Selbstbewertung durch die KI. Status: gut gestützter Hinweis, kein Beweis.

---

## 6. Fachbegriffe

| Begriff | Ein-Satz-Erklärung | Wo im Projekt |
|---|---|---|
| RAG (Retrieval Augmented Generation) | Das Modell bekommt passende Textstellen aus einem Bestand mitgeliefert und antwortet nur darauf. | Modus RAG, `app/retrieval.py` (`vector_search`, `build_context`), `app/answer.py` |
| Graphgestützte RAG | Zusätzlich zu Textstellen bekommt das Modell Kanten aus einem Beziehungsgraph, Pfade zwischen den gefragten Firmen und deren Belege. | Modus Graph, `app/retrieval.py` (`match_entities`, `graph_neighborhood`, `find_paths`) |
| Pfadsuche | Kürzeste Wege (ungerichtet, bis 4 Stationen) zwischen zwei gefragten Firmen über belegte Kanten. | `app/retrieval.py` (`find_paths`, `orient_path`), Endpunkt `/api/investigations/{id}/path` |
| Embedding | Ein Text wird in eine Zahlenliste umgewandelt, die seine Bedeutung abbildet. | `app/llm.py` (`embed`), Modell text-embedding-3-small, Tabelle `chunks` (BLOB) |
| Vektor | Die Zahlenliste eines Embeddings. Ähnliche Bedeutung bedeutet kleiner Winkel (Kosinus). | `app/retrieval.py` (`vector_search`, numpy), Vorfilter in `app/pipeline.py` |
| Kontextfenster | Die Textmenge, die ein Modell pro Aufruf sehen kann. Deshalb Abschnitte à 800 Token und höchstens 8 je Quelle. | `app/chunking.py`, Kontextbau in `app/retrieval.py` |
| Inferenz | Der Moment, in dem ein trainiertes Modell eine Antwort berechnet und Tokens kostet. | Jeder Aufruf in `app/llm.py`, protokolliert in `llm_calls` |
| Structured Output | Das Modell muss in einem festen JSON-Schema antworten, nicht in freiem Text. | `app/llm.py` (`structured`), Schemas in `app/prompts.py`, Auswertung `app/extract.py` |
| Halluzination | Das Modell formuliert Inhalte, die nicht in der Quelle stehen. | Hauptrisiko, Gegenmittel Gate und Antwortprompt A-V4 |
| Quellen- und Zitationshalluzination | Erfundenes oder falsch zugeordnetes Zitat oder erfundene Quelle. Ziel des Gates. | `app/gate.py`, `app/normalize.py`, Beispiel „CATL sonstiges Volkswagen“ in `fehler.md` |
| Evidenz-Gate | Reine Funktion, die prüft, ob das Zitat im Abschnitt steht und beide Entitäten belegt sind. | `app/gate.py`, `tests/test_gate.py` |
| Entitätsauflösung | Verschiedene Schreibweisen derselben Organisation werden zu einem Knoten. | `app/normalize.py`, `app/resolve.py` (Regeln plus Modell), Tabellen `entities`, `aliases` |
| Vernetzung (größte Komponente) | Anteil der Firmen, die im größten zusammenhängenden Teilnetz liegen. Hoch heißt: wenige Inseln. | Kachel „Vernetzung“, `stats_json` (`largest_component_share`) |
| Zentrale Akteure (Betweenness) | Firmen, über die die meisten kürzesten Wege zwischen anderen Firmen laufen. | Rechtes Panel in der Übersicht |
| Selection Bias | Die Auswahl der Quellen verzerrt das Ergebnis. | `app/search.py` (`strip_added_names`, `search_many`), Prompt S-V3, Beispiel „Apple Nvidia AMD“ in `fehler.md` |
| Confirmation Bias | Eine Frage, die eine Verbindung unterstellt, erzeugt bestätigende Belege. | Antwortprompt (fester Fehlt-Satz), Test „Gibt es eine Verbindung zwischen Tesla und GM?“ |
| Automation Bias | Menschen vertrauen einer sauber aussehenden Karte zu stark. | Status „belegt_unscharf“ sichtbar, Kanten bestätigen oder verwerfen (`user_decision`), Widersprüche rot (`app/conflicts.py`), Hinweis in der Legende |
| Pipeline (kein Agent) | Feste Abfolge von Schritten, ein Modell wählt keine Werkzeuge. | `app/pipeline.py`, `docs/architektur.md` |
| Kostenbremse | Abbruch, wenn ein Budget überschritten wird. | `app/pricing.py`, `llm_calls`, `MAX_COST_PER_INVESTIGATION_USD`, `MAX_TOTAL_COST_USD` |
| Eskalation | Schwaches Abschnittsergebnis wird einmal mit dem größeren Modell wiederholt. | `app/extract.py`, nano zu mini. In Untersuchung 28: 2 Eskalationen |
| KI-Richter | Ein Modell bewertet die Ausgabe eines anderen. Schnell und günstig, aber selbst fehlbar. | `scripts/judge.py`, `docs/qualitaet.md` |

---

## 7. Vergleichsanleitung NotebookLM, Perplexity, ChatGPT (macht Dorian selbst)

Ziel: Dieselbe Frage in vier Werkzeugen stellen und auf Prüfbarkeit achten, nicht auf Eleganz.

Vorgehen:
1. Eine Frage wählen und exakt gleich verwenden. Empfehlung: die Batterie-Frage aus Untersuchung 28 („Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?“). Datum und Version des Werkzeugs notieren.
2. NotebookLM: die URLs, die Recherchekarte für Untersuchung 28 gelesen hat, als Quellen hochladen (damit die Basis gleich ist). Dieselbe Frage stellen. Zusätzlich die Mindmap erzeugen und mit der Karte vergleichen. [Die Quellenliste steht in der Tabelle `sources`, Dorian bei Bedarf Claude bitten, sie auszulesen.]
3. Perplexity: Frage ohne Quellenvorgabe, Websuche mit Quellen.
4. ChatGPT: Frage mit gutem Prompt (Rolle, Format, „nenne zu jeder Aussage die Quelle“), ohne Websuche und, falls möglich, auch mit.
5. Recherchekarte: Untersuchung 28, Karte und Antwort im Modus „Vergleich“.
6. Dann die Folgefrage „Wie hängen BMW und Volkswagen zusammen?“ in allen vier Werkzeugen stellen. Das ist die Pfadfrage, bei der RAG „keine direkte Beziehung“ sagt.

Worauf achten:
- Quellenbezug pro Aussage: Steht hinter jeder einzelnen Aussage eine Quelle, oder nur eine Liste am Ende? Lässt sich die Stelle im Text finden?
- Erfundene Verbindungen: Stichprobe von 5 Aussagen. Steht die Verbindung in der genannten Quelle wörtlich? Zählen, wie viele nicht.
- Indirekte Verbindung: Nennt das Werkzeug einen Weg über einen Dritten, und ist jede Station belegt?
- Folgefragen: Baut die Antwort auf der vorigen auf, oder beginnt sie bei null? Bleiben Quellen gleich?
- Fehlt-Fall: Frage „Gibt es eine Verbindung zwischen Tesla und GM?“ stellen. Sagt das Werkzeug „nicht belegt“ oder erfindet es eine Verbindung?
- Zusätzlich notieren: Zeit bis zur Antwort, Aufwand (Klicks), Kosten, ob die Daten das Haus verlassen.

Leere Vergleichstabelle (je Werkzeug eine Zeile, Notizen und Zahlen von Dorian):

| Kriterium | NotebookLM | Perplexity | ChatGPT | Recherchekarte |
|---|---|---|---|---|
| Datum und Modell/Version | | | | gpt-5.4-nano/mini, ID 28 |
| Anzahl Aussagen mit Quelle direkt dahinter (von gesamt) | | | | |
| Stichprobe 5 Aussagen: im Beleg wörtlich gefunden | | | | |
| Erfundene oder nicht belegbare Verbindungen | | | | |
| Kennzeichnung unsicher oder unscharf | | | | |
| Fehlt-Fall „Tesla und GM“: korrekt „nicht belegt“? | | | | |
| Indirekte Verbindung „BMW und Volkswagen“: Weg mit Belegen? | | | | |
| Folgefrage baut auf Bestand auf (ja/nein) | | | | |
| Visualisierung (Mindmap / Karte) | | | | |
| Zeit bis Antwort | | | | |
| Kosten | | | | |
| Daten verlassen die EU (ja/nein/unklar) | | | | |
| Gesamteindruck, Stärke | | | | |
| Gesamteindruck, Schwäche | | | | |

Optional: openrouter oder Monica als weiteres Vergleichswerkzeug, falls Dorian sie als Kurstool zählen will [Dorian entscheiden].

---

## 8. Screenshots

Alle in `docs/screenshots/`, 1920 mal 1080, Untersuchung 28 (lokale Kopie der Datenbank). Die Antworten in 03 und 05 sind echte Modellantworten (Prompt A-V4), 05 zeigt die Antworten untereinander in verkleinerter Darstellung.

| Datei | Zeigt | Folie |
|---|---|---|
| `01_uebersicht_batterie.png` | Karte der Batterie-Untersuchung, nichts ausgewählt, Kennzahl-Kacheln inklusive Vernetzung 78 %, rechts zentrale Akteure | 3, 6, 7 |
| `02_beleg.png` | Kante CATL liefert an BMW ausgewählt, Belegpanel mit Zitaten, Quellen, Gate-Status | 4, 7 |
| `03_antwort_auf_karte.png` | Frage „Wie hängen BMW und Volkswagen zusammen?“ im Modus Graph, Antwort mit Pfadketten, Fokus-Modus auf der Karte (zwei Pfade hervorgehoben) | 7, 8 |
| `04_verbindung_finden.png` | „Verbindung finden“ von BMW nach Volkswagen, zwei Pfade mit Zitaten im Panel | 7, 8 |
| `05_vergleich.png` | Vergleich RAG gegen Graph zur selben Frage, Antworten untereinander | 8 |
| `06_neue_recherche.png` | Dialog „Neue Recherche“ mit Tipp und Beispielfragen | 7 |
| `07_erweitert.png` | Schritt-Chip des Erweiterungsschritts angeklickt, 22 neue Kanten hervorgehoben | 7 |

Ältere Bilder `karte_batterie.png`, `karte_kamera.png`, `karte_tsmc.png` stammen aus der ersten Fassung der Oberfläche und können als Größenvergleich dienen (nicht mehr als Hauptbilder).

Noch fehlend, von Dorian oder aus anderen Dateien:
- Architektur-Diagramme (gerendert aus `docs/architektur.md`, Mermaid), Prompt-Versionslog als Ausschnitt aus `docs/prompts.md`.
- NotebookLM Antwort und Mindmap, Perplexity Antwort mit Quellen, ChatGPT Antwort (Dorians Vergleich, Abschnitt 7).
- Claude Code beim Bauen (Unteragenten) [Dorian ergänzen, geeigneter Verlauf].
