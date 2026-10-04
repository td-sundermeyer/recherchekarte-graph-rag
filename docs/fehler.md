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

