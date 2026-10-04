# Demo-Kandidaten

Stand: 2026-10-05. Erzeugt mit 20 angefragten Quellen. Tool ist themenunabhängig, Dorian wählt das Demo-Thema.
TSMC (ID 8) entstand vor der Suchverbesserung (News zuerst, kurze Anfragen), Batterie (17) und Kamera (14) danach.

Belege zählen Zitate, nicht Kanten (eine Kante kann mehrere Belege haben).

| Thema | ID | Frage | Quellen ok | Kanten | Belege belegt / unscharf / unbelegt | Gate-Quote | Kosten (Cent) | Laufzeit |
|---|---|---|---|---|---|---|---|---|
| Batteriezellen | 17 | Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz, Tesla und Stellantis, und welche Beteiligungen gibt es? | 13 | 43 | 32 / 22 / 0 | 100 % | 1.98 | 28 s |
| Halbleiter TSMC | 8 | Welche Kunden hat TSMC, wer konkurriert mit TSMC und welche Technologien nutzt TSMC? | 12 | 104 | 80 / 62 / 0 | 100 % | 3.58 | 45 s |
| Kamerasensoren | 14 | Welche Hersteller liefern Kamerasensoren für die Smartphones von Apple, Samsung, Xiaomi und Google? | 13 | 50 | 34 / 12 / 5 | 90 % | 2.49 | 34 s |

## Laden
- Lokal: Server starten und `http://127.0.0.1:8000/#<ID>` öffnen.
- Auf frischer Datenbank (z. B. nach Deployment): in der Oberfläche „JSON importieren“ und `demo_<thema>.json` wählen.

## Auffälligkeiten
- Kamerasensoren: viele `nutzt_technologie`-Kanten (Smartphone nutzt Sensor), wenige direkte `liefert_an`. Für die Leitfrage (direkte gegen indirekte Beziehungen) ist das ein gutes Beispiel für Pfade.
- TSMC: sehr dichter Graph (104 Kanten), eindrucksvoll, aber unübersichtlich. Filter in der Oberfläche nutzen.
- Batterie: mehrere Quellen zu Northvolt (Insolvenz), gut für die Testfrage historisch gegen aktuell.
