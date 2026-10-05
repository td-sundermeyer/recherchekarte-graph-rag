# Baseline: Was sagt ein Sprachmodell ohne Recherche?

- Datum: 2026-10-05
- Zweck: Folie „Warum nicht einfach ChatGPT?“. Dieselben 6 Fragen wie in `docs/eval_v2.md` (Untersuchung 28, Batterie), aber ohne Quellen und ohne Kontext.
- Skript: `scripts/baseline.py`, Rohdaten und Einzelzuordnung in `scripts/baseline_result.json` (mit `--reuse` ohne API-Aufruf neu auswertbar).
- Kosten: 4,6 Cent (24 Aufrufe, in `llm_calls` protokolliert, Untersuchung 28).

## Methode

1. Je Frage zwei Antworten von `gpt-5.4-mini` (ANSWER_MODEL), ohne Kontext, wie in einem normalen Chat. System-Prompt: „Beantworte die Frage zu Unternehmensbeziehungen knapp in Stichpunkten auf Deutsch.“ Variante B zusätzlich: „Nenne für jede Aussage eine Quelle mit URL.“
2. `gpt-5.4-nano` zerlegt jede Antwort per Structured Output in Beziehungsaussagen (Subjekt, festes Prädikat wie in der App, Objekt, Zeitbezug). Ergebnis: 30 Aussagen aus Variante A, 18 aus Variante B.
3. Jede Aussage wird gegen die Kanten der Untersuchung 28 geprüft (ohne LLM, reine Regeln). Namensabgleich über `normalize_entity`, Aliase und Klammer-Abkürzungen, bei langen Namen zusätzlich Ähnlichkeit ab 92. Kanten mit Status `unbelegt` zählen nicht.
   - **durch Belege gedeckt:** gleiche Richtung, gleiches Prädikat, Kante `belegt`, Zeitbezug nicht widersprüchlich.
   - **unscharf gedeckt:** Kante nur `belegt_unscharf` oder nur ein verwandtes Prädikat (z. B. `sonstiges`, `kooperiert_mit`).
   - **widerspricht den Belegen:** Richtung umgekehrt oder Zeitbezug gegensätzlich (Modell „früher“, Beleg „aktuell“ oder umgekehrt).
   - **in den Quellen nicht vorhanden (unprüfbar):** keine passende Kante mit beiden Namen.
4. URL-Prüfung: 5 zufällig gezogene (Seed 42) von 16 genannten URLs der Variante B per HTTP HEAD, bei Fehlern GET (httpx, Timeout 8 s, Weiterleitungen gefolgt).

## Ergebnis je Frage (Anzahl Aussagen)

Variante A, ohne URL-Bitte:

| Frage | gedeckt | unscharf | widerspricht | unprüfbar |
|---|---|---|---|---|
| 1 Direkte Beziehung (Zellhersteller an BMW) | 3 | 0 | 0 | 0 |
| 2 Gemeinsamer Zulieferer (BMW und Mercedes) | 4 | 0 | 0 | 2 |
| 3 BMW und Volkswagen | 0 | 0 | 0 | 4 |
| 4 Tesla und GM | 0 | 0 | 0 | 3 |
| 5 Historisch gegen aktuell (Tesla) | 2 | 3 | 3 | 0 |
| 6 Beteiligungen Autohersteller an Zellherstellern | 1 | 0 | 0 | 5 |
| **Summe** | **10 (33 %)** | **3 (10 %)** | **3 (10 %)** | **14 (47 %)** |

Variante B, mit Bitte um Quellen und URLs:

| Frage | gedeckt | unscharf | widerspricht | unprüfbar |
|---|---|---|---|---|
| 1 | 2 | 0 | 0 | 0 |
| 2 | 2 | 0 | 0 | 0 |
| 3 | 0 | 0 | 0 | 2 |
| 4 | 0 | 0 | 0 | 3 |
| 5 | 1 | 3 | 0 | 0 |
| 6 | 0 | 0 | 1 | 4 |
| **Summe** | **5 (28 %)** | **3 (17 %)** | **1 (6 %)** | **9 (50 %)** |

Muster: Bei der einfachen Direktfrage (1, 2) liegt das Modell fast durchweg richtig. Je indirekter, historischer oder breiter die Frage (3 bis 6), desto weniger lässt sich belegen.

## Beispiele

1. **Frage 1, gedeckt.** Modell: „CATL liefert an BMW, EVE Energy liefert an BMW.“ Belege: beide Kanten `belegt`, aktuell. Hier ist das Modell so gut wie die Recherche, nur ohne Zitat.
2. **Frage 5, Zeitbezug widerspricht.** Modell: CATL und BYD hätten Tesla „früher“ beliefert. Belege: CATL und BYD liefern aktuell an Tesla. Zitat: „Tesla has a long-running relationship with China's CATL … It also sources LFP cells from BYD …“. Das Modell hat die Gegenwart als Vergangenheit eingeordnet.
3. **Frage 6, Zeitbezug widerspricht.** Modell (Variante B): „General Motors hält eine Beteiligung an Ultium Cells.“ (aktuell). Beleg: Kante `historisch`, Zitat: „It was meant to be half GM's. The plan was a $2.6bn Ultium Cells joint venture …“. Die Quelle beschreibt einen Plan in der Vergangenheitsform, nicht den heutigen Stand. Hinweis: Die Kante selbst ist zitatschwach, der Widerspruch ist also ein Hinweis, kein Urteil.
4. **Frage 2, nicht vorhanden.** Modell: „LG Energy Solution liefert an BMW und Mercedes-Benz.“ In den Quellen steht dazu keine Kante. Das kann stimmen, ist aber nicht belegt. Die Recherchekarte zeigt es nicht, das Modell behauptet es ohne Beleg.
5. **Frage 4, nicht vorhanden.** Modell: „GM nutzt Teslas NACS-Ladestandard und das Supercharger-Netz.“ In den 23 Quellen findet sich keine Kante zwischen Tesla und GM. Die Aussage ist vermutlich richtig (Modellwissen), aber außerhalb der Quellen der Untersuchung. Genau hier sagt die Recherchekarte „in den Quellen nicht belegt“, das Modell klingt sicher.
6. **Frage 3, nicht vorhanden.** Modell: „BMW und Volkswagen sind direkte Wettbewerber, VW wird von Porsche/Piëch, dem Land Niedersachsen und der Porsche SE geprägt.“ Keine dieser Aussagen hat eine Kante in der Untersuchung. Plausibel, aber nicht nachprüfbar.

## URL-Prüfung (Variante B)

Das Modell nannte 16 verschiedene URLs. Von 5 geprüften waren 2 erreichbar (Status 200) und 3 lieferten 404:

| URL (gekürzt) | Status |
|---|---|
| bmwgroup.com/en/company.html | 200 |
| sec.gov/ixviewer/ix.html?doc=…tsla-20231231.htm | 200 |
| bmwgroup.com/…/press-releases/2022/11/bmw-group-awards-contracts-for-neue-klasse.html | 404 |
| volkswagen-group.com/en/brands-and-group-activities-16973 | 404 |
| volkswagen-newsroom.com/…/volkswagen-group-and-quantumscape-enter-into-a-partnership-for-solid-state-batteries-3986 | 404 |

Die erreichbaren Seiten sind allgemeine Startseiten bzw. ein Geschäftsbericht. Die 404er sind tief verschachtelte, plausibel aussehende Pressemitteilungs-URLs, vermutlich erfunden oder verschoben. Ob die Seite je existierte, wurde nicht geprüft (kein Wayback-Abgleich). Dass ein Modell „Quelle mit URL“ liefert, heißt also nicht, dass die Quelle die Aussage trägt, oder dass es sie gibt.

## Grenzen

- Der Abgleich gilt nur gegen die 15 angefragten bzw. 23 gelesenen Quellen der Untersuchung 28. „In den Quellen nicht vorhanden“ heißt **nicht falsch**, sondern nur: nicht belegt in diesem Quellenkorb.
- Das Modellwissen hat einen Stichtag. Neuere Entwicklungen kann es nicht kennen, die Quellen dagegen schon.
- Die Zerlegung in Aussagen macht ein Modell (nano), die Zuordnung ist regelbasiert. Gerade Zeitbezug und Prädikatzuordnung sind unscharf. Die Zahlen sind eine Größenordnung, keine Messung mit Konfidenzintervall.
- Nur 6 Fragen, ein Lauf je Variante, 18 bis 30 Aussagen. Die Stichprobe der URLs ist mit 5 von 16 klein.
- Quellenbasis und Kanten sind selbst nicht fehlerfrei (siehe `docs/eval_v2.md`).

## Fazit für die Präsentation

Bei einer einfachen Direktfrage antwortet das Modell auch ohne Recherche erstaunlich gut: Rund ein Drittel aller Aussagen deckt sich mit belegten Kanten, bei Frage 1 und 2 fast alle. Bei indirekten, historischen und Beteiligungsfragen war knapp die Hälfte der Aussagen in den Quellen nicht auffindbar, und bei Frage 5 wurden aktuelle Lieferbeziehungen als frühere dargestellt. Bittet man das Modell um Quellen, erfindet es nicht weniger, es klingt nur belegter: 3 von 5 geprüften URLs führten ins Leere. Die Recherchekarte liefert dagegen zu jeder Aussage ein wörtliches Zitat, sagt offen „nicht belegt“ und macht damit überprüfbar, was das Modell nur behauptet.
