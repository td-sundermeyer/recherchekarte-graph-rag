# Auswertung RAG gegen Graph (vorläufig)

- Datum: 2026-10-04
- Untersuchung: 17
- Untersuchungsfrage: Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz, Tesla und Stellantis, und welche Beteiligungen gibt es?
- Kennzahlen: 13 von 20 Quellen gelesen, 24 Abschnitte, 72 Entitäten, 43 Kanten (belegt 32, unscharf 22, unbelegt 0), Gate-Zitatquote 1.0
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V2
- Status: vorläufig, Demo-Thema steht noch nicht fest. Spalte „Korrekt? (Dorian)“ füllt Dorian aus.

## Frage 1: Direkte Beziehung

**Frage:** Welche Zellhersteller liefern an Stellantis?

### RAG

> - Automotive Cells Company (ACC) liefert an Stellantis; Stellantis hat seit längerem einen Mangel an Long-Range-Batteriepacks von ACC. [A422]
> - ACC ist ein Joint Venture, das von Stellantis, Mercedes-Benz Group und TotalEnergies getragen wird. [A422]

- Kontexte: 8
- context_ids: A417, A416, A422, A415, A428, A418, A431, A429
- Tokens ein/aus: 4396 / 176
- Kosten: 0.409 Cent
- Latenz: 3.6 s

### Graph

> - Automotive Cells Company (ACC) liefert aktuell an Stellantis. [K427]
> - Automotive Cells Company / ACC ist auch als Lieferant von Long-Range-Batteriepacks an Stellantis beschrieben. [K430]

- Kontexte: 15
- context_ids: K424, K427, K430, K440, K441, K425, K426, K431, K432, A415, A428, A431, A422, A417, A416
- Tokens ein/aus: 4709 / 96
- Kosten: 0.396 Cent
- Latenz: 1.8 s

## Frage 2: Mehrere Stationen

**Frage:** Welche Autohersteller teilen sich Northvolt als Zulieferer?

### RAG

> - Als Kunden bzw. belieferten Autohersteller werden genannt: Volkswagen, Scania, BMW und Volvo [A424]
> - Zusätzlich werden als Kunden genannt: Scania, Volvo Cars, Audi und Porsche [A420]

- Kontexte: 8
- context_ids: A424, A420, A423, A419, A421, A411, A425, A430
- Tokens ein/aus: 4692 / 140
- Kosten: 0.415 Cent
- Latenz: 1.8 s

### Graph

> - Volkswagen, Scania, BMW und Volvo gehören zu den Kunden von Northvolt; der Kontext nennt dies als aktuelle Belieferung seit Mai 2022. [A424]
> - Zudem werden Scania, Volvo Cars, Audi und Porsche als Kunden genannt; diese Zuordnung ist im Kontext nur unscharf belegt. [A420]

- Kontexte: 31
- context_ids: K417, K433, K434, K435, K436, K449, K450, K451, K452, K453, K454, K455, K456, K457, K416, K421, K423, K428, K429, K437, K444, A412, A423, A424, A420, A411, A413, A414, A419, A426, A421
- Tokens ein/aus: 9445 / 180
- Kosten: 0.789 Cent
- Latenz: 2.0 s

## Frage 3: Keine belegte Beziehung

**Frage:** Beliefert CATL Volkswagen?

### RAG

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 8
- context_ids: A411, A419, A424, A423, A420, A414, A430, A412
- Tokens ein/aus: 5444 / 87
- Kosten: 0.447 Cent
- Latenz: 1.5 s

### Graph

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 30
- context_ids: K416, K428, K433, K444, K453, K455, K417, K421, K423, K429, K434, K435, K436, K445, K446, K449, K450, K451, K452, K454, K456, K457, A411, A419, A423, A424, A412, A413, A414, A420
- Tokens ein/aus: 8719 / 87
- Kosten: 0.693 Cent
- Latenz: 2.3 s

## Frage 4: Historisch gegen aktuell

**Frage:** Welche Zellhersteller haben Tesla früher beliefert und welche liefern heute?

### RAG

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 8
- context_ids: A423, A430, A424, A420, A411, A421, A419, A434
- Tokens ein/aus: 4631 / 394
- Kosten: 0.525 Cent
- Latenz: 3.9 s

### Graph

> - **Früher beliefert:** **LG Energy Solution** und **Panasonic** lieferten an Tesla; das ist im Kontext als **historisch** belegt. [K437][K438]
> - **Heute:** **Panasonic** ist im Kontext als **aktueller** Partner von Tesla in der 21700-Zellproduktion genannt. [K439]
> - **LG Energy Solution** wird im Kontext nur als früherer Lieferant erwähnt, nicht als heutiger Lieferant. [K437][A426]

- Kontexte: 16
- context_ids: K437, K438, K439, K442, K443, K434, K458, A426, A427, A432, A433, A423, A430, A424, A420, A411
- Tokens ein/aus: 6641 / 354
- Kosten: 0.657 Cent
- Latenz: 3.3 s

## Frage 5: Folgefrage auf den Bestand

**Frage:** Welche Beteiligungen halten Autohersteller an Zellherstellern?

### RAG

> - Volkswagen hält an Northvolt einen Anteil von 21,1 %; VW ist dort der größte Anteilseigner. [A424]
> - BMW hält ebenfalls einen kleinen Anteil an Northvolt. [A424]

- Kontexte: 8
- context_ids: A411, A423, A424, A420, A419, A421, A417, A412
- Tokens ein/aus: 5497 / 193
- Kosten: 0.499 Cent
- Latenz: 2.3 s

### Graph

> - Volkswagen hält eine Beteiligung an Northvolt; der Kontext nennt Volkswagen als größten Anteilseigner mit 21,1 % (aktuell, unscharf belegt). [K455]
> - BMW hält eine kleine Beteiligung an Northvolt (aktuell, unscharf belegt). [K456]
> - Stellantis hält eine Beteiligung an Automotive Cells Company (ACC) (aktuell, unscharf belegt). [K424]
> - Mercedes-Benz hält eine Beteiligung an Automotive Cells Company (ACC) (aktuell, unscharf belegt). [K425]
> - Volkswagen ist mit PowerCo SE direkt verbunden; PowerCo SE gehört zu Volkswagen (aktuell). [K416]

- Kontexte: 44
- context_ids: K416, K417, K424, K425, K427, K428, K430, K431, K437, K438, K439, K440, K441, K442, K443, K444, K453, K455, K456, K421, K423, K426, K429, K432, K433, K434, K435, K436, K445, K446, A411, A412, A415, A419, A428, A422, A426, A427, A431, A432, A433, A424, A423, A420
- Tokens ein/aus: 12803 / 454
- Kosten: 1.212 Cent
- Latenz: 6.6 s

## Übersicht

| Nr | Typ | Modus | #Kontexte | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 4396/176 | 0.409 | 3.6 | |
| 1 | Direkte Beziehung | graph | 15 | 4709/96 | 0.396 | 1.8 | |
| 2 | Mehrere Stationen | rag | 8 | 4692/140 | 0.415 | 1.8 | |
| 2 | Mehrere Stationen | graph | 31 | 9445/180 | 0.789 | 2.0 | |
| 3 | Keine belegte Beziehung | rag | 8 | 5444/87 | 0.447 | 1.5 | |
| 3 | Keine belegte Beziehung | graph | 30 | 8719/87 | 0.693 | 2.3 | |
| 4 | Historisch gegen aktuell | rag | 8 | 4631/394 | 0.525 | 3.9 | |
| 4 | Historisch gegen aktuell | graph | 16 | 6641/354 | 0.657 | 3.3 | |
| 5 | Folgefrage auf den Bestand | rag | 8 | 5497/193 | 0.499 | 2.3 | |
| 5 | Folgefrage auf den Bestand | graph | 44 | 12803/454 | 1.212 | 6.6 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 2.295 | 8.0 | 4932 | 198 | 0.459 | 2.6 |
| graph | 3.749 | 27.2 | 8463 | 234 | 0.750 | 3.2 |

Gesamtkosten dieses Laufs: 6.044 Cent

## Beobachtungen (automatisch, vorläufig)

Stichprobe: jede Aussage der Antworten gegen die zitierten Kanten (K) und Abschnitte (A) geprüft (K-Nummer ist die Kanten-ID, A-Nummer die Abschnitts-ID). Datenbasis: 43 Kanten, davon einige inhaltlich fremde (Michael Jackson, Sony Music, Christian Levin, Ferdinand Piëch aus Rauschquellen), die in keiner Antwort auftauchen. Ein Lauf, fünf Fragen, Bewertung durch die KI selbst, keine belastbare Statistik.

**Frage 1, direkte Beziehung.** Beide Modi nennen nur ACC (Automotive Cells Company) als Lieferanten an Stellantis. Das deckt sich mit den Kanten (K427, K430) und mit A422. RAG ergänzt, dass ACC ein Joint Venture von Stellantis, Mercedes-Benz und TotalEnergies ist (A422 belegt das). Graph führt dieselbe Beziehung als zwei Punkte (K427 und K430 sind zwei Kanten zum selben Paar, die Namensvarianten ACC und Automotive Cells Company wurden nicht zusammengeführt). Kein Fehlt-Satz nötig, nichts erfunden.

**Frage 2, mehrere Stationen.** Beide Modi geben dieselben Kunden von Northvolt wieder: Volkswagen, Scania, BMW, Volvo (A424) sowie Scania, Volvo Cars, Audi, Porsche (A420). Graph kennzeichnet die zweite Gruppe als nur unscharf belegt, das stimmt mit dem Kantenstatus (belegt_unscharf) überein, RAG kennt den Status nicht. Keiner der beiden formuliert ausdrücklich das „Teilen", es ist eine Liste, keine Pfadaussage. Beide stellen die Belieferung als aktuell dar („seit Mai 2022", A424). A419 steht in beiden Kontexten und sagt, dass Northvolt insolvent ist und Scania die Sparte Northvolt Systems übernimmt; keine der Antworten erwähnt das, „aktuell" ist damit überdehnt. Graph schickte 31 Kontexte und rund 9400 Eingabetokens, RAG 8 Kontexte und rund 4700, bei gleichem Antwortinhalt.

**Frage 3, keine belegte Beziehung.** Beide Modi antworten korrekt mit dem Fehlt-Satz. In den Kanten hat CATL nur „konkurriert_mit Northvolt", in den Abschnitten steht CATL nur als Wettbewerber (A423) und in einer Aufzählung von Wettbewerbern (A431). Keine Lieferbeziehung zu VW. Nichts erfunden, nichts überdehnt.

**Frage 4, historisch gegen aktuell.** RAG antwortet mit dem Fehlt-Satz, obwohl die Information in den Daten steht: A426 sagt, Tesla ersetze Packs von „partners such as LG Energy Solution and Panasonic", und nennt LG als Lieferanten der 21700 Zellen. A426 war nicht unter den acht geholten Kontexten (A423, A430, A424, A420, A411, A421, A419, A434). Das ist ein Abruffehler der Vektorsuche, kein Erfindungsfehler. Graph findet die Information über die Kanten K437 und K438 (beide „historisch", das Zitat deckt das Ersetzen) und trennt „früher" und „heute". Einschränkung beim „heute": K439 ist nur „kooperiert_mit" (Partnerschaft für 21700 Zellen seit 2017), also kein belegter heutiger Liefervorgang. Graph schreibt „aktueller Partner", das ist im Wortlaut vorsichtig, beantwortet „liefern heute" aber nur indirekt. Die Aussage „LG wird nur als früherer Lieferant erwähnt" ist eine Abwesenheitsbehauptung und in den geprüften Abschnitten nicht widerlegt. L&F (liefert Kathodenmaterial an Tesla, K442) fehlt in beiden, passend zu „Zellhersteller".

**Frage 5, Folgefrage auf den Bestand.** RAG nennt VW (21,1 Prozent, A424) und BMW (kleiner Anteil, A424), beides korrekt. Es fehlen die Beteiligungen an ACC (Stellantis, Mercedes-Benz, K424, K425), die in A422 stehen, aber nicht geholt wurden. Graph nennt alle vier plus PowerCo (K416). Überdehnungen im Graph: Der Zusatz „aktuell, unscharf belegt" passt nicht zum Kantenzustand bei K424 und K425 (Zeitbezug „unklar", Status „belegt") und bei K456 (Zeitbezug „unklar"). Die Kante K455 hat die Richtung falsch (Northvolt besitzt Beteiligung an Volkswagen), Graph liest richtig aus dem Zitat „Mit 21,1 Prozent ist Volkswagen auch größter Anteilseigner". PowerCo (2022 von VW gegründet, „gehoert_zu") ist eine Tochter, kein Anteil an einem fremden Zellhersteller; die Aufnahme ist vertretbar, aber weiter gefasst als die Frage. Kosten: Graph 44 Kontexte, rund 12800 Eingabetokens, 1,2 Cent gegen 0,5 Cent bei RAG.

**Zusammenfassung.** Erfundene Aussagen: keine gefunden. Fehlt-Satz richtig in Frage 3, falsch in Frage 4 (RAG). Überdehnt: Zeitbezug „aktuell" bei Northvolt (beide Modi, Frage 2) und bei drei Beteiligungskanten (Graph, Frage 5). Hinweise auf einen Vorteil des Graphen gibt es bei Frage 4 und 5 (RAG verfehlt Abschnitte), bei Frage 1 bis 3 liefern beide dasselbe. Kosten: RAG im Mittel 0,459 Cent, Graph 0,750 Cent je Frage, Graph schickt im Mittel 27 gegen 8 Kontexte.
