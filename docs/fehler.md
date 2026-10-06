# Fehler und Lösungen

Format: Datum, Symptom, Ursache, Lösung.

## 2026-10-04: OpenAI-Key mit Strg+V in maskierte Abfrage eingefügt
- **Symptom:** Variable `OPENAI_API_KEY` hatte nur 1 Zeichen.
- **Ursache:** Strg+V funktioniert in `Read-Host -MaskInput` im VS-Code-Terminal nicht.
- **Lösung:** Rechtsklick ins Terminal zum Einfügen. Kontrolle nur über die Länge.

## 2026-10-04: Gate ließ Zitate ohne Entitäten als „belegt“ durch
- **Symptom:** „CATL sonstiges Volkswagen“ belegt, obwohl CATL im Zitat nicht vorkommt.
- **Ursache:** Gate prüfte die Entitäten nur im Abschnitt (wie im Bauplan), nicht im Zitat.
- **Lösung:** Stehen die Entitäten nur im Abschnitt, höchstens `belegt_unscharf`. Fängt auch Fehlzuordnungen ab (Lauf 2: „ACC“ fälschlich als Deutsche Accumotive erkannt, Status unscharf).

## 2026-10-04: Wikipedia antwortet mit HTTP 403
- **Ursache:** Wikipedia sperrt gefälschte Browser-User-Agents.
- **Lösung:** Bei 403 einmal mit ehrlicher Bot-Kennung (`Recherchekarte/0.1 (...)`) wiederholen.

## 2026-10-04: Unteragent (Haiku) nannte falschen Parameter für Structured Outputs
- **Symptom:** Doku-Recherche meldete `response_format` für die Responses API.
- **Realität:** Responses API nutzt `text={"format": {"type": "json_schema", ...}}`, im echten Lauf bestätigt. `response_format` gilt für Chat Completions.
- **Lehre:** Aussagen kleiner Modelle zu API-Details am echten Aufruf prüfen.

## 2026-10-04: Wörtliche Frage als Suchanfrage liefert Duden-Seiten
- **Symptom:** "Welche Kunden hat TSMC ...?" ergab 0 Kanten. 7 von 8 Quellen waren Grammatikseiten zu "welche".
- **Ursache:** Die ganze Frage ging als Suchbegriff an SearXNG. Beim Batterie-Thema ging das nur zufällig gut.
- **Lösung:** nano formuliert 3 Stichwort-Suchanfragen (Frage-Sprache plus Englisch), Treffer werden abwechselnd gemischt. Rückfall: Füllwörter entfernen. Danach 45 Kanten, 41 belegt, 1,3 Cent.

## 2026-10-04: Suchanfragen mit Weltwissen (Selection Bias)
- **Symptom:** Das Modell schrieb "TSMC major customers Apple Nvidia AMD", obwohl die Frage keine Kunden nannte.
- **Folge:** Die Quellenauswahl bestätigt, was das Modell schon "weiß" (Selection und Confirmation Bias), statt offen zu suchen.
- **Lösung:** Im Suchanfrage-Prompt verboten, Namen zu ergänzen, die nicht in der Frage stehen. Gutes Beispiel für die Präsentation.

## 2026-10-04: Unteragent beendete alle Python-Prozesse
- **Symptom:** Beim Stoppen des Testservers nutzte der Unteragent `taskkill` für alle `python.exe`.
- **Folge:** Andere Python-Programme auf dem Rechner wären mit beendet worden.
- **Lösung:** Regel in AGENTS.md: Server nur über den Port beenden.

## 2026-10-04: Demo-Läufe mit 20 Quellen fanden kaum passende Seiten
- **Symptom:** Kamerasensoren nur 6 Kanten, Batterie überwiegend unscharf. Quellen: Google Scholar, Baumärkte, Apple-Startseiten, Preisvergleiche.
- **Ursache:** Lange Suchanfragen, Bing (allgemeine Kategorie) trifft dann Einzelwörter. SearXNG-Kategorie News liefert für dieselben Begriffe Fachartikel.
- **Lösung:** News zuerst, allgemeine Suche füllt auf; Junk-Domains und Startseiten gefiltert; kurze Anfragen (Suchprompt V2).
- **Lehre aus dem ersten Fix:** Ein Namensfilter über Großschreibung trifft im Deutschen auch Substantive. Und Beispielnamen im Prompt werden vom kleinen Modell übernommen, deshalb nur Platzhalter.


## 2026-10-05: Code-Review (Sicherheit und Robustheit)
- **SSRF:** Abruf prüft Schema, Port und aufgelöste Adressen (privat, loopback, link-local, reserviert, IPv4-mapped), Weiterleitungen manuell bis 5 Hops, jedes Ziel neu geprüft.
- **Größe und Zeit:** Streaming mit 3 MB Limit, Content-Type vor dem Lesen, 20 s je Quelle, 60 s gesamt.
- **Hängende Untersuchungen:** Beim Start wird `laeuft` zu `fehler` (Server-Neustart), Browser gibt nach 10 Minuten Polling auf.
- **Import:** Spalten-Whitelist, 30 MB Limit (413), gleiche Embedding-Dimension, sonst 400.
- **Budget:** Nur eine Recherche gleichzeitig (409), jeder LLM-Aufruf sofort protokolliert (`on_call`), keine Doppelzählung in `save_result`.
- **Auth:** `REQUIRE_AUTH=1` im Dockerfile, ohne Zugangsdaten 503 außer `/healthz`, Warnung beim Start.
- **Stille Leerergebnisse:** 0 Quellen oder nur fehlgeschlagene Extraktionen beenden die Untersuchung mit Fehler, unbekanntes Modell wird mit dem höchsten Preis verbucht.
- **Fragen:** Bezahlte Aufrufe werden auch bei Ausnahmen protokolliert.
- **Key-Fragmente:** `safe_error` maskiert `sk-...` und kürzt auf 200 Zeichen, überall genutzt, wo Fehler in DB oder Browser gehen.
- **Entitätstyp:** Ein echter Typ ersetzt den Platzhalter `organisation` aus einer Relation.
- **Gate:** Kurze Namen ("AI") treffen nur mit Wortgrenzen, nicht in "said".
- **Frontend:** Antwort auf eine Frage erscheint nur, wenn dieselbe Untersuchung noch offen ist.
- **E2E-Test:** Arbeitet auf einer Kopie der Datenbank im temporären Verzeichnis, nicht mehr auf `data/recherche.db`.

## 2026-10-05: Nur 2 von 8 Quellen ladbar (Belastungsprobe, englische Frage)
- **Symptom:** "Which companies supply lidar sensors to Volvo and Mercedes-Benz?" lud 2 von 8 Quellen, 5 Kanten.
- **Ursache:** News-Treffer von msn.com laden ihren Text per JavaScript (leer), Reuters 401, andere 403. Außerdem doppelte Suchanfragen.
- **Lösung:** Doppelt so viele Kandidaten abrufen und die ersten n ladbaren nehmen (Abruf kostet nichts), msn.com gefiltert, doppelte Anfragen entfernt. Danach 8 von 8 Quellen, 21 Kanten, 0,7 Cent.

## 2026-10-05: Karte zerfiel in Inseln (Entitätsauflösung)
- **Symptom:** Dieselbe Firma erschien unter mehreren Namen als getrennte Knoten ("Volkswagen Aktiengesellschaft", "Volkswagen", "Volkswagen-Konzern", "VW"; "Bayerische Motoren Werke Aktiengesellschaft (BMW)" und "BMW"). Kanten hingen an verschiedenen Knoten, die Karte bestand aus Inseln und Pfade zwischen Firmen blieben unsichtbar.
- **Ursache:** `normalize_entity` kannte nur wenige Rechtsformen und keine Klammer-Abkürzungen, Kürzel und Sprachvarianten ("VW") sind per Regel nicht erkennbar.
- **Lösung (Phase A):** Mehr Rechtsformen und Zusätze, Possessiv ("Toyota's") und führendes "the" fallen weg, `abbreviation_in_parens` verbindet "X (BMW)" mit "BMW". `app/resolve.py` führt deterministisch (Schlüssel, Alias, Klammer-Abkürzung) und danach per LLM (`RESOLVE_SYSTEM`, nano, ca. 0,1 Cent je Untersuchung) zusammen: Kanten umhängen, Selbstschleifen löschen, doppelte Kanten mit Belegen zusammenlegen, alles in einer Transaktion. Läuft nach jeder Recherche, Erweiterung und jedem Import, beim Serverstart für alte Untersuchungen.
- **Zahlen (lokale Datenbank, Kanten ohne Verworfene, Komponenten nur über Entitäten mit mindestens einer belegten/unscharfen Kante):**

| Untersuchung | Entitäten | Komponenten | größte Komponente |
|---|---|---|---|
| 28 Batterie vorher | 132 | 9 | 72,7 % |
| 28 Batterie nachher | 121 | 7 | 75,7 % |
| 29 Bildsensoren vorher | 93 | 4 | 86,8 % |
| 29 Bildsensoren nachher | 89 | 4 | 86,3 % |

- **Ehrlich eingeordnet:** In diesen beiden Untersuchungen waren die Varianten kaum vorhanden, deshalb ist der Effekt klein (11 bzw. 4 Merges). Was sich zusammenfinden ließ, ist richtig (Mercedes = Mercedes-Benz, GM = General Motors, Grünheide = Grünheide factory). Die Inseln entstehen hier vor allem, weil Quellen nichts voneinander wissen. Dagegen hilft die Erweiterung (`extend`), nicht die Auflösung.
- **Falsche Merges beim Testen:** Erster Prompt (R-V1) fasste "SEAT" und "SEAT/CUPRA" zusammen und ließ offensichtliche Varianten stehen (Gotion / Gotion High-Tech, Sunwoda / Sunwoda Electronic Co.). Ein Zwischenstand (R-V2 ohne Produktregel) fasste drei verschiedene Technologien von ProLogium zusammen. Prompt nachgeschärft (R-V2), danach in drei Läufen auf Kopien der Datenbank keine falsche Gruppe. Das Modell bleibt nicht deterministisch: je Lauf fehlen ein bis zwei Varianten (Gotion), es kam aber keine Mutter/Tochter-Verwechslung vor.
- **Lehre:** Die Karte wächst und Namen werden bei jedem Anhängen neu abgeglichen, deshalb gehört die Auflösung in jeden Schreibpfad. Tests blocken seitdem jeden echten API-Aufruf (`tests/conftest.py`), weil ein Test beim Einbau der Auflösung unbemerkt das Modell aufrief.

## 2026-10-05: Mehr Abschnitte pro Quelle geprüft und verworfen
- **Frage:** Fehlende Kanten (z. B. Tesla und EVE Energy) wegen Vorfilter von 3 Abschnitten pro Quelle?
- **Messung (gleiche 15 Quellen, Batterie-Frage):** 3 Abschnitte: 110 Kanten, 129 Entitäten, 3 Komponenten, 91 % im größten Netz, 4,8 Cent. 5 Abschnitte: 126 Kanten, 189 Entitäten, 9 Komponenten, 80 %, 5,6 Cent.
- **Entscheidung:** bei 3 bleiben. Mehr Abschnitte bringen vor allem Randentitäten ohne Bezug zur Frage und zerstückeln die Karte.

## 2026-10-05: Tempo (B1) und Lückenprüfung (B2)
- **B1 Tempo:** Extraktion läuft mit `EXTRACT_WORKERS` Workern (Default 8, vorher fest 4). `CostTracker.add` ist durch eine Sperre geschützt (Test mit 8 Threads), `check()` liest nur: bei 8 Workern kann die Grenze um höchstens 8 Aufrufe überschritten werden (je unter 0,2 Cent). Fortschritt wird nur im Hauptthread geschrieben. Embedding läuft schon gebündelt (ein Aufruf für Frage und alle Abschnitte, 100 Texte je Aufruf), Abruf der Seiten läuft schon parallel (asyncio, Semaphore). Kein Rate-Limit-Fehler bei 8 Workern.
- **Messung (gleiche 28 URLs, 15 Quellen, Batterie-Frage):** 4 Worker (Untersuchung 30) 47,5 s, 4,8 Cent. 8 Worker ohne Lückenprüfung (Untersuchung 32) 42,3 s, 4,7 Cent. Der Gewinn ist klein (ca. 11 %), weil Abruf, Embedding und Auflösung dazukommen und nur 32 Abschnitte zu extrahieren sind. Einzelmessungen, Laufzeit schwankt mit der OpenAI-Latenz.
- **B2 Lückenprüfung:** `app/gap.py` wählt höchstens 6 Abschnitte, in denen mindestens zwei Fokus-Entitäten stehen (in der Frage genannt oder unter den 10 meistvernetzten), aber keine Relation zwischen ihnen extrahiert wurde. Erneute Extraktion mit `ESCALATE_MODEL` und Hinweis `GAP_HINT_TEMPLATE`.

| Lauf | Kanten | belegt (Belege) | Komponenten | größte Komponente | Kosten | Laufzeit |
|---|---|---|---|---|---|---|
| 32 `GAP_CHECK=0` | 104 | 90 | 2 | 96,2 % | 4,70 Cent | 42,3 s |
| 33 `GAP_CHECK=1` | 120 (+11 durch Lücke) | 109 | 9 | 77,0 % | 7,61 Cent (+62 %) | 40,0 s |

- **Entscheidung:** Default `GAP_CHECK=0`. Kosten +62 % (Grenze war +30 %), und die Karte zerfiel stärker (mehr Randkanten, mehr Entitäten). Ehrlich eingeordnet: Je ein Lauf, die Extraktion ist nicht deterministisch, der Unterschied zwischen 32 und 33 enthält also auch Rauschen (Untersuchung 30 hatte 110 Kanten, 3 Komponenten). Ob die gesuchten Kanten (z. B. CATL liefert an Tesla und GM) fehlen oder jetzt da sind, wurde nicht einzeln geprüft. Einschaltbar mit `GAP_CHECK=1`.
- **Kosten dieser Messung:** 12,3 Cent echte OpenAI-Aufrufe (Läufe 32 und 33), protokolliert in `llm_calls`.

## 2026-10-05: Mindestähnlichkeit im Vorfilter (R1, PREFILTER_MIN_SIM)
- **Anlass:** Der Vorfilter nahm je Quelle die Top 3 Abschnitte, auch wenn die ganze Quelle kaum zur Frage passte. Das erzeugt fachfremde Inseln.
- **Messung (rückblickend, lokale Datenbank, Frage = investigations.question, Kosinus der extrahierten Abschnitte; Insel = Kante außerhalb der größten Komponente; verloren = alle Belege der Kante liegen unter der Schwelle):**

| Schwelle | verlorene Hauptkanten (28 / 29 / 30) | verlorene Inselkanten (28 / 29 / 30) |
|---|---|---|
| 0,30 | 0 / 0 / 0 | 1 / 0 / 0 |
| 0,35 | 0 / 0 / 0 | 1 / 3 / 0 |
| 0,40 | 4 / 0 / 0 | 1 / 3 / 0 |
| 0,45 | 13 / 6 / 9 | 3 / 3 / 0 |
| 0,50 | 36 / 11 / 30 | 12 / 4 / 5 |

  Basis: 28 hat 98 Haupt- und 13 Inselkanten, 29 hat 55 und 5, 30 hat 103 und 5. Ähnlichkeit der extrahierten Abschnitte: Median 0,49 bis 0,56, Minimum 0,20 (28), 0,30 (29), 0,37 (30).
- **Echter Lauf (Untersuchung 34, `PREFILTER_MIN_SIM=0.35`, gleiche 15 Quellen wie 32):** 44 Abschnitte, 32 extrahiert (wie bei 30 und 32). Die Schwelle hat auf diesen Quellen **keinen Abschnitt ausgeschlossen**, die 15 Quellen sind alle themennah. Unterschiede zu 32 sind Rauschen der Extraktion: 104 Kanten (wie 32), 4 Komponenten (32: 2, 30: 3), größte Komponente 87,5 % (32: 96,2 %, 30: 91,1 %), 3,77 Cent (32: 4,70, 30: 4,81).
- **Entscheidung:** Default 0,35. Begründung nur aus der Rückrechnung (0 Hauptkanten verloren, 4 von 23 Inselkanten entfallen, 0,40 kostet bereits 4 Hauptkanten). Ehrlich: Auf den Messquellen ist die Schwelle wirkungslos, der Nutzen zeigt sich erst bei breiten Suchen mit fachfremden Treffern und ist hier nur indirekt belegt. Kosten einer Messung: ca. 3,8 Cent (Lauf 34) plus Fragen-Embeddings (unter 0,001 Cent). Quellen ohne Abschnitt über der Schwelle erscheinen als Hinweis in `stats.notes` („N Quellen ohne Bezug zur Frage übersprungen“). Abschalten mit `PREFILTER_MIN_SIM=0`.

## 2026-10-05: E2E-Klicktest hing oder Browser-Tab stürzte ab
- **Symptom:** Der Klicktest blieb an wechselnden Stellen stehen (Test 03, 07, 20), einmal meldete Edge „Target crashed“. Speicher nach einem Kanten-Klick: 2,7 GB.
- **Ursache:** Kein Fehler der App. Die Tests riefen `page.evaluate("…emit('tap')")` auf; `emit` gibt das Cytoscape-Objekt zurück, Playwright versuchte, dieses riesige, zirkuläre Objekt in den Test zu kopieren (CPU-Profil: `serialize`/`innerSerialize`). Je nach Kartengröße Hänger oder Absturz.
- **Lösung:** Alle Aufrufe geben danach `null` zurück (`…emit('tap'), null`). Außerdem: Fragen-Embeddings werden beim Öffnen einer Untersuchung nur mit 8 s Grenze und ohne Wiederholung nachgerechnet (`RELEVANCE_LAZY_EMBED=0` schaltet es im Test ab), damit eine langsame API nie das Laden blockiert. Danach 25 von 25 E2E-Schritten in zwei Läufen grün (42 bis 57 s).
- **Lehre:** Bei einem Hänger erst messen (Profiler), dann erst den eigenen Code verdächtigen.

## 2026-10-06: Zusammenführung ließ offensichtliche Varianten stehen (Untersuchung 35)
- **Befund:** `resolve 35 -v` fand 0 Merges, obwohl mehrere PowerCo-Namen ("PowerCo SE", "PowerCo battery subsidiary") und vier Valencia-Knoten ("Valencia", "Valencia plant", "Valencia venture", "Valencia (Spain) joint venture") getrennt waren.
- **Ursache (gemessen):** Das LLM wurde aufgerufen (128 Einheiten, ein Block, `entities_resolved` war 1, aber das stoppt den manuellen Aufruf nicht) und lieferte `{"groups": []}`. Der Prompt (R-V2) verlangt „im Zweifel nicht“ und „verschiedene Standorte nicht“, und die deterministischen Schlüssel kennen nur Rechtsformen, keine Beschreibungswörter wie plant, venture, subsidiary.
- **Lösung:** (1) Deterministische Regel `_descriptor_pairs` in `app/resolve.py`: Der längere Name besteht aus dem kürzeren (mindestens 5 Zeichen, am Anfang, selbst als Entität vorhanden, gleicher Typ) plus ausschließlich Beschreibungswörtern (`DESCRIPTOR_WORDS`: plant, factory, venture, joint, subsidiary, battery, site, facility). Ortsnamen und Firmenwörter fehlen bewusst: „PowerCo Salzgitter“ (Werk) bleibt getrennt von PowerCo. (2) Prompt R-V3 mit zwei Verboten (Werk = Firma plus Ort; mehrdeutiger Kurzname wie „LG“). (3) Schutz im Code (`guard_llm_group`), weil der Prompt allein nicht reichte: In 2 von 10 Läufen auf Kopien hat das LLM trotz Prompt „LG + LG Chem + LG Energy Solution“ bzw. „PowerCo Salzgitter“ in die PowerCo-Gruppe gezogen. Der Schutz verwirft Gruppen mit Geschwisterfirmen (gleiches Erstwort, verschiedene Fortsetzung), nimmt mehrdeutige Einzelnamen aus der Gruppe und entfernt Namen, die „anderer Name der Gruppe plus eine bekannte Entität (Ort)“ sind.
- **Messung auf Kopien (ohne LLM, deterministisch):** Untersuchung 35: 4 Merges (Valencia 4 zu 1, PowerCo 2 zu 1), 28 und 31: 0. Über alle 25 Untersuchungen: zusätzlich nur „Lansing plant“ zu „Lansing“ und „Sochaux plant“ zu „Sochaux“ (richtig). Mit LLM und Schutz: 6 von 6 Läufen auf 35 identisch (124 Entitäten), 28: 0 Merges, 31: nur „Gotion“ = „Gotion High-Tech“.
- **Nicht zusammengeführt, bewusst:** Daimler / Mercedes-Benz, LG / LG Chem / LG Energy Solution (im Datensatz gibt es LG Chem, daher ist „LG“ mehrdeutig; alle drei Knoten haben 0 Kanten), PowerCo Salzgitter, Salzgitter, Kenitra/Moroccan joint venture.
- **Offen, nicht behoben:** Das LLM fasst in 31 gelegentlich „Ultium Cells“ und „Ultium Cells 2“ zusammen (vermutlich zwei Werke); vorbestehend, auch mit altem Prompt. FEST® (Technologie) und „Factorial Electrolyte System Technology“ bleiben getrennt.
- **Kosten:** ca. 1 Cent (20 LLM-Läufe à 0,06 bis 0,1 Cent).

## 2026-10-06: Review-Funde (Vorfilter, Ladezeit, Schreibsperre)
- **Vorfilter:** Blieben nach `PREFILTER_MIN_SIM` weniger als 3 Abschnitte übrig, nimmt die Pipeline je Quelle die besten Abschnitte (bis `PREFILTER_TOP_N`) und schreibt „Schwelle unterschritten, beste Abschnitte genommen“ in `stats.notes`.
- **`load_investigation`:** `with_relevance=False` überspringt jetzt Relevanz, `in_question` und `summary` (die Felder fehlen dann; die Vorschlags-Route berechnet `in_question` selbst). Entitätsrelevanz in einem Durchlauf (`entity_relevance_all`), Regexe in `match_entities` per `lru_cache`. Messung (Mittel aus 5 Läufen, Untersuchung 35 / 8, Embeddings gespeichert, ohne API): voll 45 / 31 ms vorher, 42 / 28 ms nachher; ohne Relevanz 42 / 30 ms vorher, 36 / 25 ms nachher. Der Rest (ca. 35 ms) ist SQLite und Zeilenaufbau, die Graph-Zusatzberechnung war nie der Engpass. Ehrlich: kleiner Gewinn.
- **Schreibsperre:** `_step_vectors` wartet beim Speichern neuer Fragen-Embeddings höchstens 1 s (`EMBED_WRITE_WAIT_MS`, vorher bis 30 s). Bei Sperre gelten die Vektoren für diesen Aufruf, sie werden im Speicher gehalten und beim nächsten Öffnen ohne neuen API-Aufruf gespeichert.

## 2026-10-06: Rohbegriffe in Antworten („Alno —besitzt_beteiligung→ AFP“)
- **Symptom:** Im Antworttext standen Datenfeldnamen und Pfeil-Notation, und die Antworten waren zu lang.
- **Ursache:** `build_context` lieferte Kanten als „A —besitzt_beteiligung→ B (Status: belegt_unscharf; …)“. Das Modell hat dieses Format in die Antwort kopiert.
- **Lösung:** Kontext in Klartext (Prädikate ausformuliert, Prüfstand als Wörter, Gate-2-Urteil mit Grund), Prompt A-V5 verbietet Rohbegriffe ausdrücklich und begrenzt die Kurzantwort auf 2 Sätze. Kanten mit „trägt nicht“ stehen im Kontext zuletzt. Siehe `docs/prompts.md`.
- **Lehre:** Alles, was im Kontext steht, kann im Antworttext landen. Kontext so schreiben, wie die Antwort klingen soll.

## 2026-10-06 spätabends: Code-Review der Runden Tiefe, Löschen, Gate-2-Nachprüfung, Lagebild
Separater Review-Agent (nur lesend), 12 Funde, die relevanten behoben (`tests/test_review_fixes.py`, 6 Tests):
- **Kostenschutz umgehbar:** parallele Aufrufe von „Jetzt prüfen“ oder „Lagebild neu“ bestanden alle die Budgetprüfung und bezahlten dieselben Kanten mehrfach. Lösung: Sperre je Untersuchung (409), währenddessen auch kein Löschen und Erweitern.
- **CSRF:** Basic Auth schickt der Browser automatisch mit, ein POST ohne Body von einer fremden Seite hätte Prüfung oder Lagebild auslösen können. Lösung: schreibende Anfragen mit fremdem `Origin` oder `Sec-Fetch-Site: cross-site` werden mit 403 abgewiesen.
- **Lagebild-Cache zu grob:** Zusammenführung benennt Firmen um und biegt Kanten um, ohne den Status zu ändern, das alte Lagebild galt weiter. Signatur umfasst jetzt Namen, Endpunkte, Prädikat, Zeitbezug, Beleganzahl, Prompt-Version und Modell.
- **Belegpflicht nur formal:** eine Aussage durfte beliebige erlaubte Kanten zitieren. Jetzt zählt ein Verweis nur, wenn Subjekt oder Objekt der Kante im Satz vorkommt; versteckte Verbindungen nur mit Kanten der gemeinsamen Partner.
- **Verify verwarf bezahlte Urteile**, wenn ein einziger Batch eine kaputte Antwort lieferte (Ausnahme im Thread-Pool). Jetzt fällt nur dieser Batch aus.
- **Gesamtbudget in Pipeline-Verify und Tiefenrunden** nicht geprüft, Tiefenrecherche ohne Obergrenze über alle Runden. Jetzt `check_total_budget` in `verify_investigation` und `MAX_DEEP_COST_USD` (0,60 USD, aus dem Aufrufprotokoll gezählt).
- **Löschen nicht atomar** gegenüber gleichzeitig startender Erweiterung, halbe Schritte nach Neustart mitten in einer Tiefenrunde. Beides behoben.
- **Lehre:** Neue Kostenendpunkte brauchen dieselben drei Schutzschichten wie die alten: Sperre, Budget, Herkunft.
