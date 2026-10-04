# Prompt-Versionslog

Jede Version mit Datum, Prompt-Zweck, Änderung, Grund und behobenem Fehler. Grundlage für die Präsentation (V1 bis V3).

| Version | Datum | Prompt | Änderung | Grund / behobener Fehler |
|---|---|---|---|---|
| V1 | 2026-10-04 | Extraktion (`EXTRACT_SYSTEM_V1`) | Erste Fassung: nur explizite Beziehungen, wörtliches Zitat, feste Prädikate | Ausgangsbasis. Lauf 1: 29 Kanten, alle "belegt", aber 7 davon aus Aufzählungen ("Die Platzhirsche heißen CATL und LG Chem" → `sonstiges`), `produziert` statt `liefert_an` bei "Zellen für BMW", Zitate ohne eine der beiden Entitäten |
| V2 | 2026-10-04 | Extraktion (`EXTRACT_SYSTEM_V2`) | Gemeinsame Nennung ist keine Beziehung; Zitat muss beide Namen enthalten; Prädikate mit Richtung und Beispiel ("X produziert Zellen für Y" = liefert_an); `produziert` nie mit Unternehmen als Objekt | Lauf 2: 21 Kanten, 17 belegt, 5 unscharf, 0 Aufzählungskanten. Kosten gleich (0,71 Cent) |
