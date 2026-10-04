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
