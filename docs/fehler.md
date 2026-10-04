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
