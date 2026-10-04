# Prompt-Versionslog

Jede Version mit Datum, Prompt-Zweck, Änderung, Grund und behobenem Fehler. Grundlage für die Präsentation (V1 bis V3).

| Version | Datum | Prompt | Änderung | Grund / behobener Fehler |
|---|---|---|---|---|
| V1 | 2026-10-04 | Extraktion (`EXTRACT_SYSTEM_V1`) | Erste Fassung: nur explizite Beziehungen, wörtliches Zitat, feste Prädikate | Ausgangsbasis. Lauf 1: 29 Kanten, alle "belegt", aber 7 davon aus Aufzählungen ("Die Platzhirsche heißen CATL und LG Chem" → `sonstiges`), `produziert` statt `liefert_an` bei "Zellen für BMW", Zitate ohne eine der beiden Entitäten |
| V2 | 2026-10-04 | Extraktion (`EXTRACT_SYSTEM_V2`) | Gemeinsame Nennung ist keine Beziehung; Zitat muss beide Namen enthalten; Prädikate mit Richtung und Beispiel ("X produziert Zellen für Y" = liefert_an); `produziert` nie mit Unternehmen als Objekt | Lauf 2: 21 Kanten, 17 belegt, 5 unscharf, 0 Aufzählungskanten. Kosten gleich (0,71 Cent) |
| V3 | 2026-10-04 | Extraktion (`EXTRACT_SYSTEM_V3`) | Zeitbezug = ob die Beziehung noch besteht, nicht wann sie begann; Richtungsbeispiel für `gehoert_zu` (kleinere Einheit ist Subjekt) | Auswertung (docs/eval.md, Frage 5) zeigte "VW gründete 2022 Power-Co" als historisch. Erster V3-Test: Zeitbezug richtig, aber Mutter/Tochter zweimal vertauscht, daher Richtungsbeispiel ergänzt. Danach 2 von 2 Läufen auf demselben Abschnitt korrekt (Power-Co aktuell, Northvolt historisch, Richtung stimmt). 0,14 bis 0,16 Cent je Abschnitt |
| A-V1 | 2026-10-04 | Antwort (`ANSWER_SYSTEM_V1`) | Guardrails: nur Kontext, Verweise [K]/[A], Pfade statt direkter Beziehung, fester Fehlt-Satz | Ausgangsbasis. Fehler: Fehlt-Satz wurde pauschal an Antworten mit Treffern angehängt, am Ende Angebote ("Wenn du möchtest, kann ich …") |
| A-V2 | 2026-10-04 | Antwort (`ANSWER_SYSTEM_V2`) | Fehlt-Satz nur bei völligem Fehlen oder gezielt für den fehlenden Teil; keine Einleitung, keine Angebote | Test "Welche Zellhersteller beliefern BMW und Stellantis?": beide Modi ohne falschen Anhängsatz. RAG nennt 2 Lieferbeziehungen (8 Kontexte), Graph 6 (21 Kontexte) |

