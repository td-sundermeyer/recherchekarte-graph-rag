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


## Finale Demo (empfohlen)

- Datei: `demo_batterie_final.json` (Untersuchung 35, Stand 2026-10-06, nach verbesserter Zusammenführung). In der App per JSON importieren („JSON importieren“, Datei wählen), lokal alternativ `http://127.0.0.1:8000/#35`.
- Frage: Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt? (15 Quellen)
- Erweiterungsfrage: Welche Zellhersteller beliefern Stellantis und Hyundai? (8 Quellen)

| Kennzahl | Vor Erweiterung | Nach Erweiterung |
|---|---|---|
| Quellen gelesen | 15 | 23 |
| Entitäten | 88 | 124 |
| Kanten | 74 | 88 |
| Belege belegt / unscharf / unbelegt | 64 / 27 / 5 | 87 / 32 / 5 |
| Komponenten | 3 | 5 |
| Anteil größte Komponente | 85,5 % | 67,7 % |
| Kosten gesamt | 3,13 Cent | 4,43 Cent |
| Laufzeit | 37,7 s | 62,0 s (gesamt) |

Meistvernetzt: Tesla, Gotion (je 18), Volkswagen, PowerCo SE, Stellantis (je 10), LG Energy Solution, ACC (je 9). Bekannte Schwächen: Daimler und Mercedes-Benz sind bewusst getrennt (historisch verschiedene Firmen), ebenso LG, LG Chem und LG Energy Solution (mehrdeutig bzw. Mutter/Tochter) und Werke wie „PowerCo Salzgitter“ (hängen per „gehört zu“ an PowerCo). Zusammengeführt am 06.10.: PowerCo battery subsidiary mit PowerCo SE, vier Valencia-Knoten zu einem (Stand vorher 128 Entitäten, 92 Kanten). BMW und Mercedes-Benz haben nur je 3 Kanten. Auswertung dazu: `docs/eval_v3.md`.

## Für die Live-Demo empfohlen: Untersuchung 28 (`demo_batterie_karte.json`)
Stand 05.10. nachts. Batterie-Frage mit 15 Quellen plus Erweiterung „Welche Zellhersteller beliefern Mercedes-Benz und an wem ist CATL beteiligt?“: 112 Kanten, 148 Entitäten, 78 % im größten Netz, 6,5 Cent, 88 s.
Getestet: „Wie hängen BMW und Volkswagen zusammen?“ (Graph: Pfade über CATL und Samsung SDI, RAG: keine direkte Beziehung), „Verbindung finden“ GM nach BMW ergibt keinen Pfad, Zeitfilter „Früher 14“. Ablauf: `docs/spickzettel.md`.

