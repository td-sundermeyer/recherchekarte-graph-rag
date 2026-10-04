# Smoke Tests

Stand: 2026-10-05

## Testläufe

| Lauf | Frage | Status | n_sources_ok | n_relations | cost_usd | runtime_s | Fehler |
|------|-------|--------|--------------|------------|----------|-----------|--------|
| 1 | Which companies supply lidar sensors to Volvo and Mercedes-Benz? | fertig | 2 | 5 | 0.0021 | 13.1 | nein |
| 2 | Welche Beziehungen hat Northvolt? | fertig | 2 | 35 | 0.010965 | 15.9 | nein |
| 3 | Mit wem kooperiert Siemens Energy? | fertig | 1 | 1 | 0.000881 | 5.8 | nein |
| 4 | Welche Farbe hat der Himmel bei Sonnenuntergang? | fertig | 5 | 2 | 0.002589 | 12.9 | nein |
| 5 RAG | Wer hat Northvolt übernommen? | fertig | - | - | 0.00591 | 3.3 | nein |
| 5 Graph | Wer hat Northvolt übernommen? | fertig | - | - | 0.00758 | 2.7 | nein |
| 6 RAG | Beliefert Northvolt Toyota? | fertig | - | - | 0.00521 | 1.9 | nein |
| 6 Graph | Beliefert Northvolt Toyota? | fertig | - | - | 0.00215 | 1.4 | nein |
| 7 | pytest -q | 1 Fehler | - | - | - | 2.44 | ja |

## Antworten Lauf 5 und 6

### Lauf 5: "Wer hat Northvolt übernommen?"

**RAG:** "Die verbliebenen wesentlichen Vermögenswerte von Northvolt sollten von dem US-amerikanischen Hersteller Lyten übernommen werden; im August 2025 kündigte Lyten die Übernahme der Northvolt-Stammfabrik, des Entwicklungszentrums in Västerås, des geplanten Werks Drei bei Heide und sämtlichen geistigen Eigentums an."

**Graph:** "Lyten hat die verbleibenden Northvolt-Vermögenswerte übernommen; im August 2025 kündigte Lyten die Übernahme der Northvolt-Stammfabrik, weiterer Werke sowie des geistigen Eigentums an."

### Lauf 6: "Beliefert Northvolt Toyota?"

**Beide Modi:** "In den untersuchten Quellen wurde keine direkte Beziehung gefunden."

## Auffälligkeiten

1. **Lauf 1:** Nur 2 von 8 angeforderten Quellen geladen, aber Extraktion erfolgreich mit 5 Relationen.

2. **Lauf 2:** Sehr erfolgreich mit 35 Relationen (24 belegt, 11 unscharf/unbelegt).

3. **Lauf 3:** Mit 1 Quelle nur 1 Relation extrahiert, erwartungsgemäß.

4. **Lauf 4:** Thema ohne Unternehmensbezug brachte nur 2 Relationen (1 belegt, 1 unbelegt), kein sauberes Nebenprodukt für nicht relevante Fragen, aber keine Laufzeitfehler.

5. **Lauf 5:** Beide Modi funktionieren, Graph ist 37% schneller (2.7 vs. 3.3 s), RAG kostet 22% mehr (0.00758 vs. 0.00591).

6. **Lauf 6:** Graph-Modus deutlich kostengünstiger (0.00215 vs. 0.00521 USD) und schneller (1.4 vs. 1.9 s) bei korrekter Erkennung fehlender Relation.

7. **Lauf 7:** Ein Test schlägt fehl: `test_no_literal_backslash_n`. Das Dockerfile enthält wörtliches "\n" statt Zeilenumbruch im ENV-Block.

8. **Gesamtkosten:** 0.038285 USD, deutlich unter 8-Cent-Limit.
