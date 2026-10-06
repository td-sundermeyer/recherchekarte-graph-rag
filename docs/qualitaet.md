# Qualitätsmessung: trägt das Zitat die Kante, und lohnt mini statt nano?

Stand 04.10.2026. Skripte: `scripts/judge.py` (Teil A), `scripts/model_compare.py` (Teil B). Rohdaten: `scripts/judge_result.json`, `scripts/model_compare_result.json`.
Prompt V3, Preise nach `app/pricing.py`. Alle Calls stehen im Gesamtzähler (`llm_calls`, ohne Untersuchung). Kosten beider Teile zusammen 0,098 USD.

## Methode

**A, semantische Stichprobe.** Das Evidenz-Gate prüft nur, ob das Zitat wörtlich im Text steht und beide Namen vorkommen. Ob das Zitat Prädikat, Richtung und Zeitbezug inhaltlich trägt, prüft es nicht. Dafür wurden mit festem Seed 42 je Untersuchung 8, 14 und 17 zufällig Kanten mit Status `belegt` oder `belegt_unscharf` gezogen (geplant 13, 13, 14, bestes Zitat je Kante). `gpt-5.4-mini` (reasoning medium, Structured Output) bekam nur Zitat, Subjekt, Prädikat samt Definition, Objekt und Zeitbezug und urteilte `ja`, `teilweise` oder `nein` mit Fehlerart. Danach habe ich alle Urteile selbst gegen das Zitat gelesen.

**B, Modellvergleich.** 12 Abschnitte (je 4 aus 8, 14, 17, Seed 42, nur `extracted=1`) wurden mit `gpt-5.4-nano` und `gpt-5.4-mini` extrahiert. Gleicher Prompt `EXTRACT_SYSTEM`, gleiches Schema, reasoning low, direkter Aufruf ohne Eskalation, danach das Gate. Überschneidung zählt gleiche Tripel aus normalisiertem Subjekt, Prädikat und normalisiertem Objekt.

**Abweichung vom Auftrag.** Das Kostenlimit von 10 Cent gesamt hat bei A nach 33 von 40 Kanten gegriffen (5,1 Cent). Die letzten 7 Kanten (alle aus Untersuchung 17) sind nicht bewertet. Untersuchung 17 ist deshalb nur mit 7 Kanten vertreten.

## Ergebnisse A (33 bewertete Kanten)

| Urteil des Richters | Anzahl | Anteil |
|---|---|---|
| ja | 14 | 42 % |
| teilweise | 4 | 12 % |
| nein | 15 | 45 % |

| Fehlerart | Anzahl |
|---|---|
| keiner | 14 |
| nicht_belegt | 9 |
| entitaet_falsch | 5 |
| falsches_praedikat | 4 |
| falsche_richtung | 1 |
| falscher_zeitbezug | 0 |

Nach Gate-Status getrennt (der wichtigste Befund):

| Gate-Status | n | ja | teilweise | nein |
|---|---|---|---|---|
| belegt | 22 | 14 | 3 | 5 |
| belegt_unscharf | 11 | 0 | 1 | 10 |

Nach Untersuchung: 8: 7 ja, 0 teilweise, 6 nein. 14: 6 ja, 2 teilweise, 5 nein. 17: 1 ja, 2 teilweise, 4 nein (nur 7 bewertet).

Typische Beispiele:

1. **Gut getragen** (belegt, ja): TSMC liefert_an UNISOC. Zitat: „Most fabless semiconductor companies such as AMD, Apple, ... are customers of TSMC, as are emerging companies such as Allwinner Technology, HiSilicon, Spectra7, and UNISOC.“
2. **Falsche Richtung** (belegt, nein): Automotive Cells Company besitzt_beteiligung TotalEnergies. Zitat: „... Automotive Cells Company, or ACC, the battery manufacturer jointly established by Stellantis, Mercedes-Benz, and TotalEnergies.“ TotalEnergies ist Mitgründer von ACC, nicht umgekehrt. Das Gate kann das nicht sehen, weil beide Namen im Zitat stehen.
3. **Falsches Subjekt** (belegt, nein): TSMC produziert Solar CIGS-PV-Module, historisch. Zitat: „Von 2009 bis 2015 produzierte die Tochterfirma TSMC Solar CIGS-PV-Module.“ Es produzierte die Tochter, nicht TSMC selbst.
4. **Möglichkeit statt Tatsache** (belegt, nein): Northvolt konkurriert_mit CATL. Zitat: „... Northvolt gehört zu den wenigen europäischen Start-ups, die tatsächlich mit den großen asiatischen Anbietern wie CATL, LG Energy Solution oder BYD konkurrieren könnten.“ Der Konjunktiv trägt keine bestehende Konkurrenz.
5. **Entität steht nicht im Zitat** (belegt_unscharf, nein): Apple’s iPhone 17 Pro nutzt_technologie ProRes RAW. Zitat: „Support for both ProRes RAW and 4K with Dolby Vision at 120fps is more than most will ever need ...“ Das Gerät kommt im Zitat nicht vor.
6. **Prädikat zu stark** (belegt, nein): Tesla produziert 4680 cell. Zitat: „... the holy grail 4680 cell that Tesla developed for use with new products like the Cybertruck.“ Entwickelt ist nicht produziert.

## Nachprüfung durch mich

Ich habe alle 33 Urteile gegen das Zitat gelesen, nicht nur 15. Ich widerspreche in 6 Fällen (18 %), in 1 weiteren Fall bin ich unsicher.

- Richter zu streng (3): Xiaomi 18 Fold nutzt_technologie Leica-Kamerasystem (das Gerät enthält das System, aus meiner Sicht ja), Vivo nutzt_technologie Zeiss („three Zeiss-branded cameras“, teilweise statt nein), PowerCo SE gehoert_zu Volkswagen („von Volkswagen 2022 gegründete“, nach Prompt V3 ja statt teilweise).
- Richter zu milde (3): Xiaomi produziert Surge chip („custom Surge chip“ heißt entwickelt, nicht produziert, teilweise statt ja), Oppo nutzt Samsung 200MP sensors (Zitat spricht von „moving toward“ und nicht bestätigter Partnerschaft, nein statt teilweise), Northvolt liefert_an Volkswagen (Zitat nennt Northvolt nicht, nein statt teilweise).
- Unsicher: TSMC kooperiert_mit Denso (das Zitat zählt Gemeinschaftsunternehmen auf, TSMC steht als Subjekt aber nur im Kontext davor).
- Fehlerart: Bei Dolby Vision (iPhone 17 Pro) passt `nicht_belegt` besser als `entitaet_falsch`. Die Fehlerart ist insgesamt unschärfer als das Urteil.

Die Richtung der Abweichungen hebt sich ungefähr auf. Der Kernbefund bleibt: Zwischen belegt und belegt_unscharf liegt ein klarer Unterschied, und auch bei belegt sind 8 von 22 Kanten nicht sauber getragen (36 %).

## Ergebnisse B (12 Abschnitte)

| Kennzahl | gpt-5.4-nano | gpt-5.4-mini |
|---|---|---|
| Relationen gesamt | 20 | 19 |
| belegt | 11 | 14 |
| belegt_unscharf | 8 | 5 |
| unbelegt | 1 | 0 |
| Gate-Quote (nicht unbelegt) | 95 % | 100 % |
| Kosten gesamt | 0,0094 USD | 0,0373 USD |
| Kosten je Relation | 0,00047 USD | 0,00196 USD |
| Latenz je Aufruf (Mittel) | 2,8 s | 3,5 s |
| fehlgeschlagene Aufrufe | 0 | 0 |

Überschneidung: 6 gleiche Tripel in beiden Läufen, 14 nur nano, 13 nur mini, 33 insgesamt (18 % Übereinstimmung). Beschränkt auf Tripel, die das Gate nicht verwirft: 5 gemeinsam, 14 nur nano, 14 nur mini.

## Fazit für die Reflexion

Das Gate garantiert, dass jedes belegte Zitat wörtlich im Quelltext steht und beide Namen vorkommen. Zitationshalluzination ist damit praktisch ausgeschlossen (im Lauf B wurde nur 1 von 39 Relationen verworfen). Das Gate garantiert nicht, dass das Zitat die Aussage trägt: In der Stichprobe waren 8 von 22 `belegt`-Kanten falsch oder zu stark gedeutet (falsche Richtung, falsches Subjekt, Konjunktiv, Prädikat zu stark). Die Verschärfung, Kanten ohne Entität im Zitat nur als `belegt_unscharf` zu führen, bestätigt sich: Von 11 solchen Kanten trug keine ein `ja`. `belegt_unscharf` sollte in der Oberfläche daher als „bitte prüfen“ gelten, und der Nutzerentscheid je Kante bleibt nötig. Mini statt nano kostet in dieser Stichprobe rund das Vierfache (0,037 gegen 0,009 USD) und ist etwas langsamer, liefert aber mehr saubere Zitate (14 gegen 11 `belegt`, 100 % gegen 95 % Gate-Quote). Ob mini auch inhaltlich richtiger deutet, wurde nicht gemessen. Die bestehende Eskalation von nano auf mini bei schwacher Gate-Quote ist deshalb eine vernünftige Mischung. Ein pauschaler Wechsel auf mini wäre bei diesen Beträgen vertretbar, ist als Qualitätsgewinn aber nicht belegt.

## Grenzen

- Kleine Stichprobe: 33 Kanten, 12 Abschnitte, drei Untersuchungen zu Halbleitern, Kameras und Batterien. Prozentwerte sind Größenordnungen, keine belastbaren Raten. Teil B hat zu wenige Relationen für einen Qualitätsvergleich der beiden Modelle.
- Untersuchung 17 ist in A unterrepräsentiert (7 Kanten), das Budget hat die übrigen 7 verhindert.
- Der Richter ist ein KI-Modell derselben Familie wie einer der Extraktoren (mini) und kann irren. Ich habe nachgeprüft, aber auch meine Urteile sind subjektiv, vor allem bei `teilweise`.
- Der Richter sieht nur das Zitat, nicht den Abschnitt. Das ist gewollt streng (das Zitat soll die Beziehung allein tragen), kann `belegt_unscharf` aber härter bewerten, als ein Mensch mit Kontext es täte.
- Die geringe Tripel-Überschneidung (18 %) liegt zum Teil an unterschiedlichen Namensformen und Prädikatswahl bei derselben Aussage, nicht nur an echten Unterschieden. Das wurde nicht von Hand aufgelöst.
- Vollständigkeit wird nicht gemessen: Was beide Modelle übersehen haben, fehlt hier.

## Prompt V4 gegen V3

Ziel: Der Richter fand bei `belegt` nur 64 % inhaltlich getragen. V4 ergänzt V3 um Regeln gegen Spekulation (Konjunktiv, Gerüchte, Absichten), gegen "entwickelt" als "produziert", für eine Richtungsprüfung und dafür, dass das Zitat die Beziehung selbst aussagen muss. Gemessen mit nano auf denselben 12 Abschnitten wie in Teil B, dasselbe Gate, derselbe Richter (Funktion und Prompt aus `scripts/judge.py`). Skript `scripts/prompt_compare.py`, Rohdaten `scripts/prompt_compare_result.json`.

| Kennzahl | V3 | V4 |
|---|---|---|
| Relationen gesamt | 20 | 18 |
| belegt | 11 | 13 |
| belegt_unscharf | 8 | 3 |
| bewertet (belegt und unscharf) | 19 von 19 | 12 von 16 |
| `ja` unter belegt | 7 von 11 (64 %) | 3 von 10 (30 %) |
| ja / teilweise / nein (bewertete) | 10 / 4 / 5 (53 % / 21 % / 26 %) | 3 / 1 / 8 (25 % / 8 % / 67 %) |
| Kosten Extraktion | 0,0094 USD (aus Teil B übernommen) | 0,0125 USD |

Das Budget von 6 Cent war nach 27 Richterurteilen erreicht. Bei V4 blieben 4 Kanten unbewertet, 3 davon mit Status belegt. Selbst wenn alle drei `ja` wären, läge V4 bei 6 von 13 (46 %) und damit unter V3. Kosten dieses Laufs 0,0593 USD (V4 Extraktion 0,0125, Richter 0,0468).

Beispiele aus den Rohdaten:
- "The Xiaomi 17 Ultra uses Qualcomm's latest Snapdragon 8 Gen 5": V3 Subjekt Xiaomi 17 Ultra, Urteil ja. V4 Subjekt Xiaomi, Urteil nein.
- "LOFIC sensors like the Sony LYT-901 use a larger format": V4 machte daraus `Sony LYT-901 gehoert_zu Sony`, Urteil nein. Das Zitat sagt das nicht, der Name enthält nur "Sony".
- "TSMC plans to start using High-NA EUV in 2030": V3 führte das als `belegt_unscharf`, V4 als `belegt`. Beide Urteile nein, die Absichtsregel hat die Kante nicht verhindert.

Fazit: V4 verbessert die inhaltliche Treue in dieser Messung nicht, sondern verschlechtert sie. nano wählt unter V4 allgemeinere Subjekte (Xiaomi statt Xiaomi 17 Ultra) und leitet Beziehungen aus Namensbestandteilen ab, außerdem sind weniger Kanten `belegt_unscharf` und mehr `belegt`, ohne dass die Qualität dahinter steht. V4 wird deshalb nicht aktiviert, V3 bleibt Standard. Die Regeln lassen sich nur mit einem stärkeren Extraktionsmodell oder einer Prüfung nach der Extraktion erneut testen.

Grenzen: Sehr kleine Stichprobe (20 und 18 Relationen, 12 Abschnitte aus drei Untersuchungen zu Halbleitern, Kameras und Batterien). Ein einziger Lauf, V3 stammt aus dem Lauf von Teil B und wurde nicht erneut extrahiert, die Streuung zwischen Läufen ist unbekannt. Der KI-Richter widersprach bei meiner Nachprüfung in etwa 18 % der Fälle, Unterschiede von wenigen Kanten liegen daher im Rauschen. 4 V4-Kanten sind unbewertet. Die Richtung des Ergebnisses ist trotzdem deutlich.


## Gate 2: inhaltliche Prüfung mit nano (06.10.)
**Ziel:** Das Evidenz-Gate garantiert nur, dass das Zitat wörtlich in der Quelle steht. Gate 2 prüft zusätzlich, ob das Zitat die Beziehung trägt (Prädikat, Richtung, Zeitbezug, Spekulation, richtige Entität). Umsetzung `app/verify.py`, Prompt `VERIFY_SYSTEM` (V-V1), bis zu 15 Kanten pro Aufruf, Modell gpt-5.4-nano.

**Messung gegen den KI-Richter (gpt-5.4-mini, 33 Kanten aus `scripts/judge_result.json`, Skript `scripts/gate2_measure.py`):**

| nano (reasoning medium) | Richter „nein“ (15) | Richter „ja“ (14) | Richter „teilweise“ (4) |
|---|---|---|---|
| trägt nicht | 13 | 0 | 1 |
| teilweise | 1 | 1 | 2 |
| trägt | 1 | 13 | 1 |

- Schlechte Kanten erkannt (trägt nicht oder teilweise): 14 von 15 (93 %). Gute Kanten fälschlich als „trägt nicht“: 0 von 14.
- Mit reasoning „low“ deutlich schwächer: 8 von 14 guten Kanten nur „teilweise“, 4 schlechte als „trägt“. Deshalb Standard „medium“.
- Kosten: 0,87 Cent für 33 Kanten (medium), im Betrieb 2,3 bis 2,9 Cent je Untersuchung (Untersuchungen 35 und 28).
- **Entscheidung:** eingebaut, Standard an (`VERIFY=1`). Das Gate bleibt deterministisch und unverändert; Gate 2 ist ein zusätzliches, als KI-Urteil gekennzeichnetes Merkmal.

**Ergebnis im Betrieb:** Untersuchung 28: 66 trägt, 24 teilweise, 21 trägt nicht. Untersuchung 35: 36 / 23 / 26. Häufigste Gründe: Zeitbezug, Prädikat, falsche Entität, nicht ausgesagt, Spekulation.
**Beispiel Demo-Pfad BMW und Volkswagen:** CATL liefert an BMW und an Volkswagen: beide „trägt“. Samsung SDI liefert an BMW: „teilweise“ (nur frühere Verträge, keine ausdrückliche Lieferung). Samsung SDI liefert an Volkswagen: „teilweise“ (Lieferung ab 2026, eher künftig als aktuell).
**Grenzen:** 33 Kanten Stichprobe, Richter ist selbst ein Modell (ca. 18 % Widerspruch bei menschlicher Nachprüfung), nano ist nicht deterministisch.
