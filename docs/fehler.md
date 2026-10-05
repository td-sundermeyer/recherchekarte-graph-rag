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
