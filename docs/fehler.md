# Fehler und Lösungen

Format: Datum, Symptom, Ursache, Lösung.

## 2026-10-04: OpenAI-Key mit Strg+V in maskierte Abfrage eingefügt
- **Symptom:** Variable `OPENAI_API_KEY` hatte nur 1 Zeichen.
- **Ursache:** Strg+V funktioniert in `Read-Host -MaskInput` im VS-Code-Terminal nicht.
- **Lösung:** Rechtsklick ins Terminal zum Einfügen. Kontrolle nur über die Länge.
