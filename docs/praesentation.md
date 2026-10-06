# Präsentation: Materialsammlung

Zweck: Rohmaterial für Dorians Gamma-Folien (15 bis 30 Minuten, Abschlussprojekt Modul „KI-Analyst“, Präsentation Fr 09.10.2026). Stand 05.10.2026 (Endstand vor der letzten Politur). Alle Zahlen stammen aus `data/recherche.db` (nur lesend ausgewertet) oder aus den genannten Dateien. Wo Daten fehlen, steht „[Dorian ergänzen]“. Das Demo-Drehbuch steht nur noch in `docs/spickzettel.md` (eine Seite, druckbar).

Begriffsdisziplin für alle Folien: „graphgestützte RAG“ (nicht „Microsoft GraphRAG“), kein „eigenes Modell trainiert“, die App ist eine Pipeline und kein Agent. Claude Code mit Unteragenten darf beim BAUEN so heißen.

**Kernbotschaft:** Aus vielen Quellen eine belegte, zusammenhängende Karte, die indirekte Verbindungen zeigt.

Problemstellung: KI-Recherche liefert schnelle Antworten, aber man kann nicht nachprüfen, welche Verbindung auf welcher Quelle beruht. Jede Folgefrage beginnt bei null, und wer wissen will, wie zwei Firmen über Dritte zusammenhängen, bekommt „keine direkte Beziehung“.

Leitfrage: Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG-Suche, und wann ist sie nur zusätzlicher Aufwand?

Roter Faden: Projekt 1 (Bewerbungsassistent, Make) und Projekt 2 (PROVENANCE, n8n) folgen „keine Aussage ohne Beleg“. Dieses Projekt überträgt das auf Recherche, als eigener Code. App live unter https://recherche.td-sundermeyer.de (Basic Auth, Zugangsdaten nur bei Dorian).

Demo-Thema: Batteriezellen, finale Untersuchung lokal ID 35 (Export `demo/demo_batterie_final.json`, Direktlink `http://127.0.0.1:8000/#35`). Frage: „Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?“ Erweitert um Stellantis und Hyundai.

Zum Stand der Oberfläche: Die Funktionen Zeitfilter („Alle/Aktuell/Früher/Offen“), Fortschrittsbalken mit Prozent und Restzeit sowie verständliche Fehlermeldungen kamen in der Nacht vor dem Vortrag dazu. [Nach Einbau prüfen, ob sie wie beschrieben laufen, und bei Bedarf Screenshots neu aufnehmen.]
---

## 1. Foliengliederung (12 Folien, ca. 20 Minuten)

| Nr | Folie | Inhalt | Min | Bilder |
|---|---|---|---|---|
| 1 | Titel | Recherchekarte: aus vielen Quellen eine belegte, zusammenhängende Karte. Name, Modul, Datum | 0:30 | |
| 2 | Problem, Leitfrage, roter Faden | KI-Antworten sind schnell, aber nicht prüfbar, und zeigen keine indirekten Verbindungen. Leitfrage. Projekt 1 (Make), 2 (n8n), 3 (eigener Code): „keine Aussage ohne Beleg“ | 1:30 | |
| 3 | Lösung in einem Bild | Frage, Suche, Seiten, Abschnitte, Extraktion mit Zitat, Gate, Zusammenführen der Entitäten, Karte, Folgefragen und Pfade. Diagramme aus `docs/architektur.md` | 1:30 | 08, Mermaid |
| 4 | Werkzeuge und Fachbegriffe | Claude (Konzept), Claude Code mit Unteragenten (Bauen), NotebookLM, Perplexity, ChatGPT (Baselines), Gamma. Dazu RAG, Embedding, Structured Output, Halluzination und das Evidenz-Gate als Gegenmittel (Beispiel „CATL sonstiges Volkswagen“ ohne CATL im Zitat). Zuordnung zu den Kursbereichen: [Dorian ergänzen] | 1:30 | 09 |
| 5 | Prompting | Je Prompt-Familie eine Zeile mit Problem, Änderung, Zahl (Abschnitt 3): Extraktion V1 bis V3 (V4 verworfen), Antwort A-V1 bis A-V4.2, Suche S-V1 bis S-V3, Zusammenführung R-V1 bis R-V3 mit Guard | 2:00 | |
| 6 | Entitätsauflösung und „Messen vor Einschalten“ | Gleiche Firma unter vier Namen zerreißt die Karte. Regeln plus KI plus Guard im Code. Danach die Lehre: Lückenprüfung, Vorfilter und Prompt V4 wurden gemessen und nicht eingeschaltet (Abschnitt 2 und 5) | 1:30 | |
| 7 | Live-Demo | 5 bis 6 Minuten, Drehbuch in `docs/spickzettel.md` | 5:00 | 06, 07 als Rückfall |
| 8 | Ergebnis: RAG gegen Graph und Baselines | Auswertung `docs/eval_v3.md` (Demo 35) und `docs/eval_v2.md`, Pfade bei „BMW und Tesla“ und „BMW und Volkswagen“. Eine Zeile zum Vergleich mit NotebookLM, Perplexity, ChatGPT (Abschnitt 7) | 2:00 | 11, 05, 03, 04 |
| 9 | Biases und Grenzen | Selection Bias (Nachrichtensuche), Confirmation Bias, Automation Bias. Grenzen: Extraktion übersieht Kanten, Gate prüft Zitat statt Bedeutung, KI-Richter (Abschnitt 5) | 1:30 | 09, 10 |
| 10 | Betriebliche Anwendung und Weiterentwicklung | Lieferantenrisiko, Wettbewerbsanalyse, Due Diligence. Danach: Auswertung durch Menschen, lokale Modelle, Kantenvorschläge | 1:30 | 12 |
| 11 | Fünf Ebenen und KI-Kompass | Modell, Plattform, Werkzeug, Infrastruktur. Ausdrücklich Pipeline, kein Agent. Datenschutzampel grün, EU-Server gegen US-API offen benannt | 1:00 | |
| 12 | Lernentwicklung und Fazit | Eigene Reflexion von Dorian, Antwort auf die Leitfrage, Einordnung ins KI-Umfeld | 1:30 | |

Summe: 21 Minuten bei 5 Minuten Demo. [Dorian beim Üben mit Stoppuhr prüfen, die Minuten sind Schätzungen.]

**15 Minuten:** Folie 4 und 11 zu einer verbinden, Folie 6 auf einen Satz in Folie 3 ziehen, Folie 10 auf einen Satz in Folie 12, Demo auf 3 Minuten (Spickzettel Schritte 3 bis 6), Prompting auf 1 Minute (nur Extraktion V1 gegen V3 und Antwort A-V2 gegen A-V4.2).

**30 Minuten:** Dazu: Folie zum Gate im Detail (Ablauf in 7 Schritten, `README.md`), beide Architektur-Diagramme, Kosten und Kostenbremse, die sechs Fragen aus `docs/eval_v3.md` einzeln, Qualitätsmessung mit KI-Richter (`docs/qualitaet.md`), Demo auf 8 Minuten mit Neustart einer Recherche und Erweiterung (Spickzettel Schritte 2, 10, 11).

**Zuordnung zum Bewertungskatalog (200 Punkte):**

| Kriterium | Wo im Material |
|---|---|
| Problemstellung | Folie 2, Abschnitt 5 „Antwort auf die Leitfrage“ |
| Mindestens 5 Kurstools aus 3 Bereichen | Folie 4, Abschnitt 7 (Vergleich). Welche Tools zu welchem Bereich zählen: [Dorian ergänzen, Kursliste einsetzen] |
| Fachbegriffe | Abschnitt 6, Folie 4 |
| Prompting | Abschnitt 3, Folie 5 |
| Prototyp | Live-Demo, Folie 7, `README.md` |
| Kreativität | Gate als reine Funktion, Pfadsuche, „Messen vor Einschalten“ |
| Präsentation | Foliengliederung, `docs/spickzettel.md` |
| Reflexion mit Chancen und Grenzen | Abschnitt 5, Folie 9 |
| Betriebliche Anwendung, Weiterentwicklung | Abschnitt 5, Folie 10 |
| Lernentwicklung | Abschnitt 5 (Platzhalter für Dorians Text), Folie 12 |
| Einordnung | Abschnitt 5 „Einordnung ins KI-Umfeld“, Folie 11 |

---

## 2. Kennzahlen mit Herkunft

Hinweis zur Zählung: `n_belegt` und `n_unscharf` in `stats_json` zählen Belege (Zeilen in `evidence`), nicht Kanten. Eine Kante kann mehrere Belege haben, deshalb ist die Summe größer als die Kantenzahl. Kanten zählen nach Gesamtstatus (bester Beleg), ohne verworfene.

### Finale Demo: Untersuchung 35 (Batterie, 15 Quellen plus Erweiterung um Stellantis und Hyundai)

| Kennzahl | Vor Erweiterung | Nach Erweiterung (Stand der Demo) |
|---|---|---|
| Quellen gelesen | 15 | 23 (1 Quelle ohne Bezug übersprungen) |
| Abschnitte (extrahiert) | | 52 (39) |
| Entitäten | 88 | 124 |
| Kanten | 74 | 88 |
| Belege belegt / unscharf / unbelegt | 64 / 27 / 5 | 87 / 32 / 5 |
| Gate-Zitatquote | | 0,96 |
| Eskalationen auf mini | | 0 |
| Komponenten (Teilnetze) | 3 | 5 |
| Anteil im größten Netz („Vernetzung“) | 85,5 % | 67,7 % |
| Kosten | 3,13 Cent | 4,43 Cent (0,0443 USD, `stats_json.cost_usd`) |
| Laufzeit | 37,7 s | 62,0 s gesamt |
| Meistvernetzt | | Tesla und Gotion (je 18), Volkswagen, PowerCo SE, Stellantis (je 10) |

Herkunft: `investigations` (stats_json, cost_usd, runtime_s) in `data/recherche.db`, Spalte „Vor Erweiterung“ aus `demo/README.md`. Die Auswertung `docs/eval_v3.md` nennt 128 Entitäten und 92 Kanten, das ist der Stand vor der Zusammenführung vom 06.10. (PowerCo battery subsidiary mit PowerCo SE, vier Valencia-Knoten zu einem). BMW und Mercedes-Benz haben in Untersuchung 35 nur je 3 Kanten, das schwächt Fragen zu diesen Herstellern. Die Screenshots 06 bis 12 stammen aus Untersuchung 28 (Bild 08 aus 31).

### Frühere Batterie-Läufe (Untersuchung 28 und 30, Demo-Stand vom 05.10.)

| Kennzahl | Untersuchung 28 (erweitert) | Untersuchung 30 (neu, gleiche Quellen) |
|---|---|---|
| Kanten | 112 (91 belegt, 20 unscharf, 1 unbelegt) | 110 (76 belegt, 32 unscharf, 2 unbelegt) |
| Entitäten | 148 | 129 |
| Komponenten | 8 | 3 |
| Anteil im größten Netz | 78 % | 91 % |
| Kosten, Laufzeit | 6,52 Cent, 88,0 s | 4,81 Cent, 47,5 s |

Weitere Untersuchungen derselben Pipeline: Bildsensoren (ID 29): 60 Kanten, 89 Entitäten, 4 Komponenten, 86,3 % im größten Netz, 2,64 Cent, 44,8 s. Früher (Suche S-V2, Stand 04.10.): Kamerasensoren ID 14, 50 Kanten, 2,49 Cent; Batterie ID 17, 43 Kanten, 1,98 Cent; TSMC ID 8, 104 Kanten, 3,58 Cent. Ehrlich dazu: In ID 14 sind 32 von 50 Kanten `nutzt_technologie`, nur 1 ist `liefert_an`.

### Vernetzung: vorher und nachher

| Messung | Komponenten | größtes Netz | Herkunft |
|---|---|---|---|
| Untersuchung 28 vor der Zusammenführung | 9 | 72,7 % | `docs/fehler.md` |
| Untersuchung 28 nach der Zusammenführung (gleiche Daten) | 7 | 75,7 % | `docs/fehler.md` |
| Untersuchung 30 (gleiche Quellen, neue Pipeline) | 3 | 91 % | DB |
| Untersuchung 35 vor / nach Erweiterung | 3 / 5 | 85,5 % / 67,7 % | `demo/README.md`, stats_json |

Ehrlich eingeordnet: Die reine Zusammenführung bewegt die Zahl wenig (72,7 auf 75,7 Prozent, 11 Zusammenführungen). Der Sprung auf 91 Prozent in Untersuchung 30 kommt aus einem neuen Lauf mit nicht deterministischer Extraktion, die Ursache ist nicht sauber getrennt. Eine Erweiterung vergrößert die Karte und lässt neue Inseln entstehen (35: 85,5 auf 67,7 Prozent). Fehlende Verbindungen kommen auch daher, dass Quellen nichts voneinander wissen. Deshalb zeigt die Oberfläche das Kernnetz (größtes Netz plus Firmen aus der Frage) und klappt Inseln ein.

### Folgefragen RAG gegen Graph

| Kennzahl | RAG | Graph | Herkunft |
|---|---|---|---|
| Mittel Kosten je Frage, V3 (6 Fragen, Untersuchung 35, A-V4.2) | 0,51 Cent | 0,81 Cent | `docs/eval_v3.md` |
| Mittel Latenz | 3,4 s | 3,6 s | `docs/eval_v3.md` |
| Mittel Kontexte | 8,0 | 31,2 | `docs/eval_v3.md` |
| Mittel Eingabetokens | 5101 | 9912 | `docs/eval_v3.md` |
| Selbstbewertung der KI, V3 | 2 korrekt, 3 teilweise, 1 falsch | 3 korrekt, 2 teilweise, 1 falsch | `docs/eval_v3.md` |
| Selbstbewertung der KI, V2 (Untersuchung 28, A-V4) | 3 korrekt, 2 teilweise, 1 falsch | 4 korrekt, 2 teilweise, 0 falsch | `docs/eval_v2.md` |
| V2, Mittel Kosten je Frage | 0,54 Cent | 0,85 Cent | `docs/eval_v2.md` |
| Frühere Auswertung (15 Fragen, A-V2) | 6 korrekt, 7 teilweise, 2 falsch, 0,55 Cent | 6 korrekt, 9 teilweise, 0 falsch, 0,57 Cent | `docs/eval_uebersicht.md` |

Der Graph ist mit Pfadkontext etwa das 1,6-Fache teurer als RAG, bei etwa dem 4-fachen Kontext (V3). Die frühere Auswertung ohne Pfadblock zeigte praktisch gleiche Kosten, Ursache nicht geprüft, plausible Annahme: längere Antwortprompts mit Pfadblock und mehr Kanten. Klarer Vorteil in V3: Frage 2 („gemeinsamer Zulieferer BMW und Tesla“): RAG verneinte und zitierte dazu einen Beleg (A895), der den Satz nicht enthält, der Graph fand CATL mit dem Pfad BMW ← CATL → Tesla.

### Entwicklungskosten und Umfang

| Kennzahl | Wert | Herkunft |
|---|---|---|
| Gesamtkosten Modellaufrufe | 1,350 USD (ca. 1,35 USD) bei 1268 Aufrufen | `llm_calls`, Summe, 04.10.2026 18:14 bis 05.10.2026 18:25 UTC |
| Nach Modell | gpt-5.4-mini 0,744 USD (278 Aufrufe), gpt-5.4-nano 0,597 USD (767), Embeddings 0,010 USD (223) | `llm_calls` |
| Nach Zweck | Extraktion 0,685, Antworten Graph 0,330, Antworten RAG 0,206, KI-Richter 0,098, Zusammenführung 0,015, Embeddings 0,010, Entitätsrückfall 0,004, Suchanfragen 0,003 USD | `llm_calls`, `purpose` |
| Tests | 185 Unit-Tests bestanden (`pytest -q` am 05.10.2026: „185 passed, 32 skipped“, die übersprungenen sind E2E ohne `E2E=1`), dazu E2E-Klicktest mit 25 Schritten (Edge, zwei Läufe grün) | `pytest -q`, `HANDOFF.md` |
| Prompt-Versionen | 18 Einträge in 5 Familien | `docs/prompts.md` |
| Kostenbremsen | 0,25 USD je Untersuchung, 0,05 USD je Folgefrage, 5,0 USD global | `README.md`, `app/pricing.py` |

Nicht in `llm_calls`: einzelne frühe CLI-Läufe ohne DB (wenige Cent, laut `HANDOFF.md`) und die Kosten von Claude (Konzept, Bauen mit Claude Code). [Dorian ergänzen, falls er das Abo oder den Verbrauch nennen will.] Die Zahl ist über die früheren Stände gewachsen (0,26 USD am 04.10., 1,04 USD am 05.10. mittags), weil Auswertungen, Qualitätsmessungen, Zusammenführung, Erweiterungen und Tests dazukamen. Die Summe endet mit dem letzten protokollierten Aufruf (05.10. 18:25 UTC), später protokollierte Läufe stünden nicht darin.

---

## 3. Prompting: Vorher/Nachher (Herkunft: `docs/prompts.md`, Zahlen aus der DB)

Folienidee: je Version eine Karte mit „Problem“, „Änderung im Prompt“, „Zahl danach“. Auf der Folie nur eine Zeile je Version, Details im Backup.

### Extraktion

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| V1 | Ausgangsbasis. 29 Kanten, alle „belegt“, aber 7 aus Aufzählungen („Die Platzhirsche heißen CATL und LG Chem“ als `sonstiges`), `produziert` statt `liefert_an` bei „Zellen für BMW“, Zitate ohne eine der beiden Entitäten | Erste Fassung: nur explizite Beziehungen, wörtliches Zitat, feste Prädikate | Basis: 29 Kanten, 7 Aufzählungskanten |
| V2 | siehe V1 | Gemeinsame Nennung ist keine Beziehung. Zitat muss beide Namen enthalten. Prädikate mit Richtung und Beispiel | 21 Kanten, 17 belegt, 5 unscharf, 0 Aufzählungskanten, Kosten gleich (0,71 Cent) |
| V3 | „VW gründete 2022 Power-Co“ als historisch gelesen, Mutter und Tochter vertauscht | Zeitbezug heißt: besteht die Beziehung noch. Richtungsbeispiel für `gehoert_zu` | 2 von 2 Läufen auf demselben Abschnitt korrekt, 0,14 bis 0,16 Cent je Abschnitt |
| V4 (verworfen) | KI-Richter: bei `belegt` nur 64 % inhaltlich getragen | V3 plus Regeln gegen Spekulation und für Richtungsprüfung | Gemessen schlechter: 30 % statt 64 % getragen. Lehre: bei kleinen Modellen ist mehr Regeltext nicht automatisch besser, jede Änderung messen (`docs/qualitaet.md`) |

| V5 (aktiv, 06.10.) | Live-Untersuchung Küchenindustrie: 30 von 59 Kanten laut Gate 2 nicht getragen („Nobilia nutzt Gabelstapler“, Wettbewerberliste als Konkurrenz, Personen als Knoten) | V3 plus zwei kurze Regeln: nur Eigennamen als Subjekt/Objekt, Wettbewerberliste ergibt keine Kante | Gleiche Abschnitte, Gate 2 als Prüfer (`scripts/extract_compare.py`): Küche nicht getragen 14 → 4, Batterie 22 → 7, getragene Firma-zu-Firma-Kanten Batterie 3 → 7, Kosten gleich. mini nicht besser bei 3- bis 4-fachen Kosten. Lehre aus V4 bestätigt: wenige gezielte Sätze statt vieler Regeln |
Hinweis: Die Zahl 29 Kanten (V1) steht nur in `prompts.md`, nicht in der heutigen DB.

### Antwort

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| A-V1 | Fehlt-Satz pauschal an Antworten mit Treffern angehängt, am Ende Angebote | Guardrails: nur Kontext, Verweise [K] und [A], fester Fehlt-Satz | Basis |
| A-V2 | siehe oben | Fehlt-Satz nur bei Fehlen, keine Einleitung, keine Angebote | „Welche Zellhersteller beliefern BMW und Stellantis?“: RAG 2 Lieferbeziehungen, Graph 6, beide ohne falschen Anhängsatz |
| A-V3 und A-V3.1 | Dorians Live-Test: V2 listete Merkmale nach Quellen, beantwortete die Frage nicht direkt, verschwieg Lücken, zu viel Kontext (42) | Fester Aufbau Kurzantwort, Belege, Nicht belegt, höchstens 5 Belege, ca. 130 Wörter, Graph-Kontext gedeckelt (20 Kanten, 8 Abschnitte) | Gegenprobe an 3 Fragen: Stärken bleiben, 16 bis 28 Kontexte, 0,7 bis 0,9 Cent |
| A-V4 | Graph-Modus ignorierte indirekte Verbindungen oder stellte sie als direkte dar | Pfadregel: Kette „A → B → C“ in der Kurzantwort, jede Station mit Verweis, Pfeil nur Leserichtung | BMW und Volkswagen: RAG „keine direkte Beziehung“, Graph zwei belegte Pfade über CATL und Samsung SDI. Erste Fassung las die Richtung falsch, daher der Zusatz. Tesla und EVE Energy: RAG fand den direkten Vertrag, den die Extraktion nicht als Kante hatte, Pfade ersetzen RAG nicht |
| A-V4.1 | Bei einer allgemeinen Bestandsfrage 6 Pfade ohne Bezug, und Zeitbezug „unklar“ wurde als „unscharf belegt“ gelesen | Pfade nur zwischen 2 bis 3 ausdrücklich genannten Entitäten, Kontextzeile „Status: …; Zeitbezug: …“ | Bestandsfrage 0 Pfade, BMW und Volkswagen weiterhin 2 belegte Pfade (0,8 bis 0,95 Cent) |
| A-V4.2 (aktiv) | „BMW → CATL → Volkswagen“ las sich wie „BMW liefert an CATL“ | Pfeile der Kette in Beziehungsrichtung („BMW ← CATL → Volkswagen“) | Kurzantwort „beide werden von CATL und von Samsung SDI beliefert, keine direkte Geschäftsbeziehung“ (0,8 Cent). In V3 keine erfundenen oder vertauschten Pfade in 6 Graph-Antworten (`docs/eval_v3.md`) |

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
| R-V2 | siehe oben | Artikel und generische Firmenwörter sind Varianten, paarweise vergleichen, Geschäftseinheiten und verschiedene Produkte nicht zusammenfassen | 28: 132 auf 121 Entitäten, 29: 93 auf 89, 0,1 Cent je Untersuchung, drei Läufe ohne falsche Gruppe. Beispielnamen stammen aus den Testdaten, Wirkung auf fremde Themen ungeprüft |
| R-V3 (aktiv) | Untersuchung 35: das Modell lieferte 0 Gruppen trotz PowerCo- und Valencia-Varianten. Umgekehrt zog es in 2 von 10 Läufen LG, LG Chem und LG Energy Solution oder ein Werk („PowerCo Salzgitter“) in eine Firmengruppe | Zwei Verbote im Prompt (Werk = Firma plus Ort, mehrdeutiger Kurzname bleibt allein) und im Code eine deterministische Regel für Beschreibungswörter (plant, venture, subsidiary …) plus Schutz `guard_llm_group` | 6 von 6 Läufen auf 35 identisch (4 Zusammenführungen), 28 ohne, 31 nur Gotion High-Tech. Der Prompt allein war nicht stabil, erst Prompt plus Code (`docs/fehler.md`) |

### Lückenprüfung (nicht aktiv)

| Version | Problem vorher | Änderung | Zahl danach |
|---|---|---|---|
| G-V1 | Kanten fehlten, obwohl der Text sie nennt („CATL liefert an Tesla und GM“) | Erneute Extraktion mit mini für höchstens 6 Abschnitte, Zusatz „Pay special attention to relationships between: A, B, C“ | +11 Kanten, aber +62 % Kosten (4,7 auf 7,6 Cent) und die Karte zerfiel stärker (2 auf 9 Komponenten, ein Lauf, Rauschen möglich). Standard aus (`GAP_CHECK=0`) |

---

## 4. Demo-Drehbuch

Das Drehbuch (Vorbereitung, Klickschritte mit Sprechsatz, „Wenn etwas hakt“, Zahlen, Antworten auf Fragen) steht ausschließlich in [docs/spickzettel.md](spickzettel.md). Hier nur, was darüber hinaus gilt:

- Dauer: 5 bis 6 Minuten, gekürzt auf 3 Minuten mit den Schritten 3 bis 6.
- Karte, Belegpanel, Filter, Zeitfilter und Pfadsuche laufen ohne API. Nur neue Recherchen und Fragen brauchen die OpenAI-API und SearXNG. Keine neue Recherche ohne Netz starten.
- Die Demo-Untersuchung ist 35. Die Antwort auf „BMW und Volkswagen“ liefert dort nur eine lange Kette (6 Kanten über Tesla, LG Energy Solution und „LFP cells“), der saubere Pfad BMW ← CATL → Volkswagen stammt aus Untersuchung 28. Für die Demo daher „BMW und Tesla“ (Pfad über CATL, `docs/eval_v3.md` Frage 2) und als Beispiel für „formal belegt, inhaltlich dünn“ Tesla und Volkswagen (Frage 3).
- Live-Demo auf Untersuchung 28 (Batterie, erweitert, Rückfall `demo/demo_batterie_karte.json`), Ablauf wie im Spickzettel `docs/spickzettel.md`. Getestet: „Wie hängen BMW und Volkswagen zusammen?“ (RAG: keine direkte Beziehung, Graph: Pfade über CATL und Samsung SDI), „Verbindung finden“ GM nach BMW ergibt ehrlich keinen Pfad. Demo 35 (`demo/demo_batterie_final.json`) ist die Alternative mit neuester Pipeline. Nicht live zeigen: „Welche Zulieferer haben Tesla früher beliefert und welche liefern heute?“ (Graph mit Zeitfehler in Demo 35, Frage 5).
- Rückfall bei Netzproblemen: Screenshots 11 und 05 (Antworten), 06 (neue Recherche), lokal starten oder JSON importieren.

---

## 5. Reflexion

### Chancen
- Prüfbarkeit statt Vertrauen: jede Kante der Demo (Untersuchung 35, 88 Kanten) hängt an einem wörtlichen Zitat mit Quelle und Abschnitt.
- Das Gate ist eine reine Funktion ohne Modell, mit Tests (`tests/test_gate.py`, 14 Tests). Es fand reale Fehler (siehe unten).
- Indirekte Verbindungen: Wo RAG „keine direkte Beziehung“ sagt, zeigt der Graph belegte Umwege (Untersuchung 28: BMW und Volkswagen über CATL und Samsung SDI, Untersuchung 35: BMW und Tesla über CATL, dort verneinte RAG die Verbindung). Entscheidend ist die Entitätsauflösung: Erst wenn „VW“, „Volkswagen“ und „Volkswagen-Konzern“ ein Knoten sind, gibt es überhaupt Pfade und ein zusammenhängendes Netz.
- Die Karte wächst: Erweitern hängt Quellen, Knoten und Kanten an (Untersuchung 28: 92 auf 112 Kanten, 29 neue Knoten; Untersuchung 35: 74 auf 88 Kanten, 88 auf 124 Entitäten), Folgefragen bauen auf dem Bestand auf.
- Kosten sind klein: 2 bis 7 Cent je Untersuchung (Demo 35: 4,43 Cent), 0,5 bis 0,9 Cent je Folgefrage, 1,35 USD für die gesamte Entwicklung (`llm_calls`).

### Messen vor Einschalten
Mehrere Ideen sahen gut aus und wurden erst nach einer Messung bewertet. Drei davon blieben aus:
- **Lückenprüfung** (G-V1): +11 Kanten, aber +62 % Kosten und eine stärker zerstückelte Karte (2 auf 9 Komponenten). Standard aus, einschaltbar mit `GAP_CHECK=1`.
- **Mehr Abschnitte je Quelle** (5 statt 3): 126 statt 110 Kanten, aber 9 statt 3 Komponenten und 80 statt 91 % im größten Netz. Es bleibt bei 3.
- **Extraktions-Prompt V4** mit mehr Regeln gegen Spekulation: bei „belegt“ nur 3 von 10 bewerteten inhaltlich getragen gegen 7 von 11 bei V3. Verworfen.
Eingeschaltet wurde, was die Messung trug: der **Vorfilter** `PREFILTER_MIN_SIM=0,35` (rückgerechnet an 3 Untersuchungen: 0 Hauptkanten verloren, 4 von 23 Inselkanten entfallen; auf den Messquellen ohne Wirkung, der Nutzen zeigt sich erst bei breiten Suchen und ist nur indirekt belegt) und die Zusammenführung mit Schutz im Code. Lehre: Jede Änderung messen, bei kleinen Modellen ist mehr Regeltext nicht automatisch besser, und was ein Prompt allein nicht stabil hält, gehört in den Code (R-V3). Herkunft: `docs/fehler.md`, `docs/qualitaet.md`, `docs/prompts.md`.

### Entitätsauflösung als Schlüssel für Vernetzung
Dieselbe Firma erschien unter mehreren Namen („Volkswagen Aktiengesellschaft“, „VW“, „Bayerische Motoren Werke Aktiengesellschaft (BMW)“ und „BMW“). Ohne Zusammenführung gibt es Inseln, und Pfade zwischen Firmen bleiben unsichtbar. Lösung: erst Regeln (Rechtsformen, Klammer-Abkürzungen, Alias), dann ein kleines Modell für Kürzel und Sprachvarianten (ca. 0,1 Cent je Untersuchung), alles in einer Transaktion nach jeder Recherche und Erweiterung. Ehrlich: Der Effekt auf die Vernetzung ist bei den Testdaten klein (72,7 auf 75,7 Prozent), die Inseln entstehen vor allem, weil Quellen nichts voneinander wissen, dagegen hilft Erweitern. Falsche Zusammenführungen traten beim Testen auf (SEAT und SEAT/CUPRA, drei ProLogium-Technologien, in Untersuchung 35 LG und LG Chem). Prompt R-V2 und R-V3 halfen, stabil wurde es erst mit dem Schutz im Code. Bewusst nicht zusammengeführt: Daimler und Mercedes-Benz, LG, LG Chem und LG Energy Solution, PowerCo Salzgitter. Die Beispiele stammen aus den Testdaten, die Wirkung auf fremde Themen ist ungeprüft.

### Grenzen (konkrete Beispiele)

| Grenze | Beispiel | Herkunft |
|---|---|---|
| Extraktion übersieht Kanten | Tesla und EVE Energy (Untersuchung 28): der direkte Vertrag steht im Text (A568), die Karte hat keine Kante, RAG fand ihn, der Graph nicht. In Untersuchung 35 hat BMW nur 3 Kanten, Fragen zu BMW und Mercedes-Benz sind dünn. Tesla und GM: im Text über CATL verbunden, in der Karte nicht, deshalb kein Pfad. „Keine Verbindung in der Karte“ ist nicht „keine Verbindung“ | `docs/prompts.md` A-V4, `docs/eval_v2.md` Frage 4 |
| Gate prüft Zitat im Abschnitt, nicht Bedeutung | „belegt“ ist kein Wahrheitsbeweis. KI-Richter: bei `belegt` 64 % inhaltlich getragen, bei `belegt_unscharf` 0 von 11. Fehldeutungen (Konjunktiv als Tatsache, „entwickelt“ als „produziert“, Richtung) laufen durch | `docs/qualitaet.md` |
| Gate-Lücke war real | „CATL sonstiges Volkswagen“ war belegt, obwohl CATL nicht im Zitat stand. Verschärfung: Entitäten nur im Abschnitt ergeben höchstens `belegt_unscharf` | `docs/fehler.md` |
| Selection Bias der Nachrichtensuche | Die Suche nimmt zuerst die News-Kategorie. Die Karte bildet ab, was Nachrichten über die Namen der Frage schreiben, nicht die Wirklichkeit. Das Modell schrieb „TSMC major customers Apple Nvidia AMD“, obwohl die Frage keine Kunden nannte. Namen werden im Code gestrichen, ein Rest bleibt | `docs/fehler.md`, `docs/prompts.md` S-V2 |
| KI-Richter und Selbstbewertung | Die Qualitätsmessung und die Auswertung RAG gegen Graph bewertet eine KI, nur stichprobenartig von Hand gegengeprüft (der Richter widersprach bei Nachprüfung in ca. 18 % der Fälle). Sechs Fragen je Modus sind keine Statistik | `docs/qualitaet.md`, `docs/eval_v2.md` |
| Fehler wandern in Antworten | Zeitbezug „unklar“ wird im Graph-Modus als „unscharf belegt“ gemeldet (Fragen 1 und 2). „Früher gegen heute“ (Tesla) macht in beiden Modi Fehler, weil in Untersuchung 28 keine `historisch`-Kante zu Tesla existiert | `docs/eval_v2.md` Frage 5 |
| Pfade formal belegt, inhaltlich dünn | Tesla und Volkswagen in Untersuchung 35: Kette Tesla ← LG Energy Solution → LFP cells ← PowerCo SE → Volkswagen, jede Kante belegt, aber der Allgemeinbegriff „LFP cells“ verbindet. Weitere Fehler V3: falscher Zeitbezug bei „früher gegen heute“, vertauschte Richtung bei einer Beteiligung (Valencia) | `docs/eval_v3.md` Fragen 3, 5, 6 |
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
- Erledigt seit dem ersten Stand: Abkürzungen und Schreibweisen zusammenführen, Deployment, echte Pfade in Antworten, Erweitern einer Karte, Kernnetz-Ansicht, Zeitfilter, Vorschlagsfragen.
- Typzuordnung des Modells stabilisieren.
- Kanten, die im Text stehen und der Extraktion fehlen, gezielt nachziehen (z. B. zweiter Durchgang nur für Paare ohne Pfad, weil die Lückenprüfung für alle Abschnitte +62 % kostete).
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
Graphgestützte Suche hilft bei Fragen, die eine Verbindung über mehrere Stationen oder einen gemeinsamen Lieferanten verlangen (V3: BMW und Tesla über CATL, RAG verneinte; V2: BMW und Volkswagen über CATL und Samsung SDI, RAG nur „keine direkte Beziehung“) und bei Bestandsfragen über mehrere Quellen. Sie hilft nicht bei Einzelfakten und beim Fehlt-Fall (gleiche Qualität, etwa 1,6-fache Kosten, 4-facher Kontext). Wo die Extraktion Kanten übersieht, den Zeitbezug oder die Richtung falsch setzt, liefert sie nicht mehr als RAG und übernimmt die Fehler (V3 Frage 5 und 6). Pfade ersetzen RAG nicht (Tesla und EVE Energy). Zusätzlicher Aufwand: Extraktion, Gate und Zusammenführung kosten bei jeder Untersuchung Zeit und Geld (Demo 35: 4,43 Cent, 62 s) und die Qualität hängt an der Suche. Belegt durch 6 Fragen je Modus in V3 und in V2 plus 15 frühere (`docs/eval_v3.md`, `docs/eval_v2.md`, `docs/eval_uebersicht.md`), Selbstbewertung durch die KI, ein Lauf je Frage. V3: RAG 2/3/1, Graph 3/2/1, der Abstand ist kleiner als in V2 (3/2/1 gegen 4/2/0), die Untersuchungen sind aber verschieden und nicht direkt vergleichbar. Status: gut gestützter Hinweis, kein Beweis.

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
| Halluzination | Das Modell formuliert Inhalte, die nicht in der Quelle stehen. | Hauptrisiko, Gegenmittel Gate und Antwortprompt A-V4.2 |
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
1. Eine Frage wählen und exakt gleich verwenden. Empfehlung: die Batterie-Frage aus Untersuchung 35 („Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?“). Datum und Version des Werkzeugs notieren.
2. NotebookLM: die URLs, die Recherchekarte für Untersuchung 35 gelesen hat, als Quellen hochladen (damit die Basis gleich ist). Dieselbe Frage stellen. Zusätzlich die Mindmap erzeugen und mit der Karte vergleichen. [Die Quellenliste steht in der Tabelle `sources`, Dorian bei Bedarf Claude bitten, sie auszulesen.]
3. Perplexity: Frage ohne Quellenvorgabe, Websuche mit Quellen.
4. ChatGPT: Frage mit gutem Prompt (Rolle, Format, „nenne zu jeder Aussage die Quelle“), ohne Websuche und, falls möglich, auch mit.
5. Recherchekarte: Untersuchung 35, Karte und Antwort im Modus „Vergleich“.
6. Dann die Folgefrage „Welche Zellhersteller beliefern sowohl BMW als auch Tesla?“ in allen vier Werkzeugen stellen. Das ist die Frage, bei der RAG in V3 die Verbindung verneinte.

Worauf achten:
- Quellenbezug pro Aussage: Steht hinter jeder einzelnen Aussage eine Quelle, oder nur eine Liste am Ende? Lässt sich die Stelle im Text finden?
- Erfundene Verbindungen: Stichprobe von 5 Aussagen. Steht die Verbindung in der genannten Quelle wörtlich? Zählen, wie viele nicht.
- Indirekte Verbindung: Nennt das Werkzeug einen Weg über einen Dritten, und ist jede Station belegt?
- Folgefragen: Baut die Antwort auf der vorigen auf, oder beginnt sie bei null? Bleiben Quellen gleich?
- Fehlt-Fall: Frage „Gibt es eine Verbindung zwischen Stellantis und Hyundai?“ stellen. Sagt das Werkzeug „nicht belegt“ oder erfindet es eine Verbindung?
- Zusätzlich notieren: Zeit bis zur Antwort, Aufwand (Klicks), Kosten, ob die Daten das Haus verlassen.

Leere Vergleichstabelle (je Werkzeug eine Zeile, Notizen und Zahlen von Dorian):

| Kriterium | NotebookLM | Perplexity | ChatGPT | Recherchekarte |
|---|---|---|---|---|
| Datum und Modell/Version | | | | gpt-5.4-nano/mini, ID 35 |
| Anzahl Aussagen mit Quelle direkt dahinter (von gesamt) | | | | |
| Stichprobe 5 Aussagen: im Beleg wörtlich gefunden | | | | |
| Erfundene oder nicht belegbare Verbindungen | | | | |
| Kennzeichnung unsicher oder unscharf | | | | |
| Fehlt-Fall „Stellantis und Hyundai“: korrekt „nicht belegt“? | | | | |
| Indirekte Verbindung „BMW und Tesla“: Weg mit Belegen? | | | | |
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

Alle in `docs/screenshots/`, 1920 mal 1080 (Bild 10 kleiner), aus Untersuchung 28 (lokale Kopie der Datenbank, 112 Kanten), Bild 08 aus Untersuchung 31. Die Demo selbst läuft auf Untersuchung 35, die Bilder zeigen dieselbe Frage und dieselben Funktionen mit etwas anderen Zahlen. Die Antworten in 03, 05 und 11 sind echte Modellantworten (A-V4 bzw. A-V4.2).

| Datei | Zeigt | Folie |
|---|---|---|
| `01_uebersicht_batterie.png` | Gesamtkarte vor der Kernnetz-Ansicht, Kennzahl-Kacheln inklusive Vernetzung 78 %, rechts zentrale Akteure | 3 (Alternative zu 08) |
| `02_beleg.png` | Kante CATL liefert an BMW, Belegpanel mit Zitaten und Gate-Status (ältere Fassung, ersetzt durch 09) | Backup |
| `03_antwort_auf_karte.png` | „Wie hängen BMW und Volkswagen zusammen?“ im Modus Graph, zwei Pfade im Fokus-Modus (A-V4) | 8 |
| `04_verbindung_finden.png` | „Verbindung finden“ von BMW nach Volkswagen, zwei Pfade mit Zitaten im Panel | 8, Rückfall Demo |
| `05_vergleich.png` | Vergleich RAG gegen Graph zur selben Frage, Antworten untereinander | 8 |
| `06_neue_recherche.png` | Dialog „Neue Recherche“ mit Tipp und Beispielfragen | 7 (Rückfall) |
| `07_erweitert.png` | Schritt-Chip des Erweiterungsschritts angeklickt, 22 neue Kanten hervorgehoben | 7, 10 |
| `08_kernnetz_legende.png` | Kernnetz (86 Firmen, 8 Inseln ausgeblendet, Untersuchung 31), feste Legende am Kartenrand, „Weitere Inseln“ | 3, 7 |
| `09_kante_klartext.png` | Kante in Klartext „CATL liefert an BMW“, „Wörtlich belegt in 5 Quellen“, Zitat mit markierten Namen, Bestätigen und Verwerfen | 4, 9 |
| `10_firma_uebersicht.png` | Firmen-Kurzübersicht BMW: „Bezieht von“, „Beteiligt an“, „Kooperiert mit“, „Verbindung zu ...“, „Zur Karte hinzufügen“ | 7, 9 |
| `11_antwort_pfade.png` | Antwortkarte: große Kurzantwort, Pfad-Chips mit Richtung, Belege mit Kantennummern, Pfade auf der Karte (A-V4.2) | 8 |
| `12_vorschlagsfragen.png` | Reiter „Fragen“ mit „Vorschläge zu dieser Karte“ (ohne Modell erzeugt, kostenlos) | 10 |

| `13_` bis `16_` | Wow-Runde 06.10. morgens: Antwort abspielen, überraschende Verbindungen, Startseite, Gate-2-Plakette am Beleg | 8, 9 |
| `17_lagebild.png` | Lagebild der Tiefen-Recherche (Untersuchung 36, 212 Kanten): Überschrift, nummerierte Kernaussagen | Höhepunkt Demo |
| `18_lagebild_belege.png` | „Belege zeigen“ bei Kernaussage 1: genau die zitierten Kanten im Fokus | Höhepunkt Demo |
| `19_lagebild_dunkel.png` | Lagebild im Dunkelmodus | Backup |
| `20_nur_firmen.png` | Ansicht „Nur Firmen“ auf der Tiefen-Recherche (Kernnetz 57 Firmen, Vernetzung 97 %) | 3 |
| `21_inhalt_pruefen.png` | Hinweis „45 Kanten sind noch nicht inhaltlich geprüft“ mit Knopf „Jetzt prüfen“ | 9 |
| `22_zeitraffer.png` | Zeitraffer der Tiefen-Recherche: „Schritt 3 von 5 … +19 Kanten“, neue Kanten leuchten | Höhepunkt Demo, 7 |
| `23_export_karte.png` | Export „Karte als Bild“ (PNG, doppelte Auflösung), direkt als Folienbild nutzbar | 3 |
| `24_pipeline.png` | Pipeline-Anzeige während der Recherche: 8 Stationen mit Erklärzeile, Station Extraktion aktiv | 5 Architektur, Demo |
| `25_praesentationsmodus.png` | Präsentationsmodus 1920x1080: Liste eingeklappt, große Beschriftungen | Backup |

Ältere Bilder `karte_batterie.png`, `karte_kamera.png`, `karte_tsmc.png` stammen aus der ersten Fassung der Oberfläche (nicht mehr als Hauptbilder).

Noch fehlend, von Dorian oder aus anderen Dateien:
- Aufnahme von Zeitfilter („Früher 14“) und Fortschrittsbalken mit Prozent auf Untersuchung 28.
- Architektur-Diagramme (gerendert aus `docs/architektur.md`, Mermaid), Prompt-Versionslog als Ausschnitt aus `docs/prompts.md`.
- NotebookLM Antwort und Mindmap, Perplexity Antwort mit Quellen, ChatGPT Antwort (Dorians Vergleich, Abschnitt 7).
- Claude Code beim Bauen (Unteragenten) [Dorian ergänzen, geeigneter Verlauf].
