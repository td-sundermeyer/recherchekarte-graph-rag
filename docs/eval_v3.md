# Auswertung V3: RAG gegen Graph, finale Demo-Untersuchung 35 (Batterie)

- Datum: 2026-10-05
- Untersuchung: 35
- Untersuchungsfrage: Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?
- Kennzahlen: 23 von 33 Quellen gelesen, 52 Abschnitte, 128 Entitäten, 92 Kanten (belegt 87, unscharf 32, unbelegt 5), Gate-Zitatquote 0.96
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V4
- Status: Auswertung vom 05.10.2026 mit Antwort-Prompt A-V4.2 (Kernnetz-Daten, Zusammenführung), ein Lauf je Frage und Modus. Fragen in `scripts/questions_final.json`, erzeugt mit `python -m scripts.eval 35 --questions scripts/questions_final.json --out docs/eval_v3.md`. Einschätzungen unten sind eine Selbstbewertung der KI nach Stichprobe gegen die Kanten und Abschnitte der Datenbank (`app.db.get_chunk`), Spalte „Dorian“ bleibt für die eigene Bewertung. Die Untersuchung ist die finale Demo (15 Quellen, erweitert um Stellantis und Hyundai, 8 Quellen). Pfade für Frage 2 und 3 wurden vorab mit `find_paths` bestätigt, für Frage 4 (Stellantis, Hyundai) existiert keiner.

## Frage 1: Direkte Beziehung

**Frage:** Welche Zellhersteller liefern an Tesla?

### RAG

> **Kurzantwort:** An Tesla liefern in den Quellen ausdrücklich **LG Energy Solution** sowie für die Megapack-/LFP-Versorgung auch **CATL** und **BYD**.  
>
> **Belege:**
> - **LG Energy Solution** liefert LFP-Zellen für Teslas neues Energiespeichersystem-Werk; Tesla hat laut Quelle einen Liefervertrag über die Zellen geschlossen [A882].
> - **LG Energy Solution** ist zudem Teil eines Deals zur Produktion von LFP-Zellen für Teslas Megapack-3-Produktion in Houston [A880].
> - **CATL** gehört zu den Herstellern, deren LFP-Batterien aktuell die Megapack-3-Systeme von Tesla speisen [A882].
> - **BYD** gehört ebenfalls zu den Herstellern, deren LFP-Batterien aktuell die Megapack-3-Systeme von Tesla speisen [A882].
>
> **Nicht belegt:** Ob Tesla in den untersuchten Quellen noch weitere Zellhersteller bezieht, steht dort nicht.

- Kontexte: 8
- context_ids: A895, A859, A860, A894, A882, A858, A893, A880
- Pfade: 0
- Tokens ein/aus: 5383 / 347
- Kosten: 0.560 Cent
- Latenz: 3.6 s

### Graph

> **Kurzantwort:** Tesla wird in den Quellen von **LG Energy Solution** und **Panasonic** beliefert; außerdem werden **CATL** und **BYD** als Hersteller genannt, von denen Tesla LFP-Batterien bezieht, allerdings nur **unscharf belegt**.  
>
> **Belege:**
> - **LG Energy Solution → Tesla**: Batteriepakete bzw. Zellen von LG Energy Solution werden als Zulieferung für Tesla genannt [K1430], [K1462].
> - **Panasonic → Tesla**: Panasonic wird ebenfalls als Lieferant für Tesla genannt [K1431], [K1433].
> - **CATL → Tesla**: CATL wird als Hersteller genannt, von dem Teslas System mit LFP-Batterien gespeist wird; die Beziehung ist **belegt_unscharf** [K1476].
> - **BYD → Tesla**: BYD wird in derselben Aussage als weiterer Hersteller genannt, von dem Tesla LFP-Batterien bezieht; die Beziehung ist **belegt_unscharf** [K1477].
> - **Historisch/aktuell**: In den Quellen wird beschrieben, dass Tesla Partnerbatterien von LG Energy Solution und Panasonic durch eigene 4680-Packs ersetzt bzw. getestet hat [K1430], [K1431], [A872].

- Kontexte: 32
- context_ids: K1410, K1411, K1412, K1413, K1430, K1431, K1432, K1433, K1434, K1440, K1441, K1446, K1447, K1462, K1463, K1476, K1477, K1414, K1415, K1418, A856, A857, A872, A873, A876, A877, A880, A882, A895, A859, A860, A894
- Pfade: 0
- Tokens ein/aus: 10393 / 375
- Kosten: 0.948 Cent
- Latenz: 3.2 s

## Frage 2: Gemeinsamer Zulieferer

**Frage:** Welche Zellhersteller beliefern sowohl BMW als auch Tesla?

### RAG

> **Kurzantwort:** In den untersuchten Quellen wird kein Zellhersteller eindeutig als Lieferant sowohl für BMW als auch für Tesla belegt.
>
> **Belege:**
> - BMW wird mit CATL-Zellen für die 2021 kommenden Elektromodelle „i4“ und „iNEXT“ genannt [A859]
> - Für Tesla wird in den Quellen nur berichtet, dass die Batteriebranche vermutet, Samsung SDI habe einen Großauftrag an eine US-Corporation, die „assumed“ Tesla sei [A895]
> - Eine Quelle nennt also BMW-CATL und eine andere nur eine mutmaßliche Tesla-Verbindung mit Samsung SDI, aber keine gemeinsame Lieferbeziehung für denselben Hersteller [A859][A895]
>
> **Nicht belegt:** Ob CATL, Samsung SDI oder ein anderer Zellhersteller in den untersuchten Quellen tatsächlich sowohl BMW als auch Tesla beliefert, steht dort nicht.

- Kontexte: 8
- context_ids: A859, A860, A895, A894, A893, A861, A878, A879
- Pfade: 0
- Tokens ein/aus: 5037 / 446
- Kosten: 0.579 Cent
- Latenz: 3.3 s

### Graph

> **Kurzantwort:** CATL beliefert sowohl BMW als auch Tesla; die Verbindung ist indirekt nur insofern zu unterscheiden, dass sie für Tesla in den Quellen **unscharf belegt** ist.
>
> **Belege:**
> - CATL liefert an BMW; der Text nennt ausdrücklich den „neueste[n] Deal mit BMW“ und dass BMW-Modelle mit CATL-Zellen ausgestattet werden [K1414], [A859]
> - CATL liefert an Tesla; genannt werden LFP-Batterien von Herstellern, „that include CATL“ für Teslas System [K1476]
> - Die Tesla-Beziehung zu CATL ist dabei als **belegt_unscharf** markiert [K1476]
>
> **Nicht belegt:** Ob es neben CATL noch weitere Zellhersteller gibt, die in den untersuchten Quellen sowohl BMW als auch Tesla beliefern, ergibt sich daraus nicht.

- Kontexte: 31
- context_ids: K1414, K1476, K1410, K1411, K1412, K1413, K1418, K1422, K1430, K1431, K1432, K1433, K1434, K1440, K1441, K1446, K1447, K1462, K1463, K1477, A859, A882, A856, A857, A860, A872, A873, A876, A895, A894, A893
- Pfade: 1
- Tokens ein/aus: 10321 / 243
- Kosten: 0.883 Cent
- Latenz: 3.9 s
  - Pfad 1: BMW ←liefert an— CATL —liefert an→ Tesla [K1414, K1476]

## Frage 3: Indirekte Verbindung ohne direkte Kante

**Frage:** Wie hängen Tesla und Volkswagen zusammen?

### RAG

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen Tesla und Volkswagen gefunden.
>
> **Belege:**
> - Die Quellen behandeln Volkswagen, PowerCo und Gotion bzw. deren Joint Ventures in Europa und Nordafrika [A878][A886].
> - Tesla wird in den untersuchten Abschnitten nicht erwähnt [A878][A886][A887].
> - Es finden sich daher keine belegten Aussagen zu einer Liefer-, Besitz- oder Kooperationsbeziehung zwischen Tesla und Volkswagen [A878][A886].
>
> **Nicht belegt:** Ob und wie Tesla und Volkswagen außerhalb dieser Quellen zusammenhängen, steht in den untersuchten Quellen nicht.

- Kontexte: 8
- context_ids: A879, A878, A889, A870, A886, A871, A881, A887
- Pfade: 0
- Tokens ein/aus: 4718 / 180
- Kosten: 0.435 Cent
- Latenz: 2.5 s

### Graph

> **Kurzantwort:** Verstanden als indirekte Verbindung: Tesla ← LG Energy Solution → LFP cells ← PowerCo SE → Volkswagen. Die Quellen zeigen damit eine Kette über Lieferbeziehungen und Technologiebezug, keine direkte Tesla-Volkswagen-Beziehung.
>
> **Belege:**
> - LG Energy Solution liefert an Tesla; in den Quellen werden von Partnern wie LG Energy Solution stammende Batteriepacks für Tesla genannt [K1430].
> - LG Energy Solution produziert LFP cells [K1471].
> - PowerCo SE nutzt LFP cells als Technologiegrundlage [K1469].
> - PowerCo SE gehört zu Volkswagen [K1442].
>
> **Nicht belegt:** Eine direkte Beziehung zwischen Tesla und Volkswagen wird in den untersuchten Quellen nicht genannt.

- Kontexte: 31
- context_ids: K1430, K1471, K1469, K1442, K1410, K1411, K1412, K1413, K1421, K1423, K1425, K1426, K1427, K1428, K1431, K1432, K1433, K1434, K1435, K1437, A872, A880, A875, A878, A856, A857, A860, A870, A879, A889, A886
- Pfade: 1
- Tokens ein/aus: 9653 / 195
- Kosten: 0.812 Cent
- Latenz: 2.2 s
  - Pfad 1: Tesla ←liefert an— LG Energy Solution —produziert→ LFP cells ←nutzt technologie— PowerCo SE —gehoert zu→ Volkswagen [K1430, K1471, K1469, K1442]

## Frage 4: Paar ohne Verbindung in den Quellen

**Frage:** Gibt es eine Verbindung zwischen Stellantis und Hyundai?

### RAG

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen Stellantis und Hyundai gefunden.
>
> **Belege:**
> - Stellantis wird in den Quellen im Zusammenhang mit Batterieknappheit, Werksstillständen und ACC genannt, nicht zusammen mit Hyundai in einer Beziehung wie Kooperation, Beteiligung oder Belieferung [A902] [A900] [A897].
> - Hyundai wird separat als Automobilhersteller beschrieben, der ein eigenes Batterieforschungszentrum aufbaut und Batterieoperationen stärker in-house holt [A898].
> - Eine gemeinsame Nennung im selben Quellenkontext reicht hier nicht als Beleg für eine Unternehmensbeziehung zwischen Stellantis und Hyundai aus [A898] [A902].
>
> **Nicht belegt:** Ob Stellantis und Hyundai in irgendeiner Form direkt zusammenarbeiten oder geschäftlich verbunden sind, geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 8
- context_ids: A903, A902, A897, A906, A900, A905, A898, A859
- Pfade: 0
- Tokens ein/aus: 4744 / 224
- Kosten: 0.457 Cent
- Latenz: 2.3 s

### Graph

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen Stellantis und Hyundai gefunden.
>
> **Belege:**
> - Zu Stellantis werden Beziehungen zu ACC, Mercedes-Benz, TotalEnergies und Factorial Energy belegt, aber nicht zu Hyundai [K1452] [K1502] [K1505] [K1512].
> - Zu Hyundai werden in den Quellen Beziehungen zu Samsung SDI und zu Batterieanbietern für Hyundai-Modelle belegt, aber nicht zu Stellantis [K1496] [K1497] [A895].
> - Die genannten Stellen zu Stellantis handeln von Batterieknappheit, ACC und Factorial, nicht von Hyundai [A900] [A901] [A907].
> - Die genannten Stellen zu Hyundai handeln von Samsung SDI, Genesis/GV90 und Volkswagen, nicht von Stellantis [A895] [A894].
>
> **Nicht belegt:** Ob Stellantis und Hyundai auf anderer Ebene zusammenarbeiten oder beteiligt sind, geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 30
- context_ids: K1452, K1497, K1502, K1503, K1505, K1506, K1507, K1510, K1511, K1512, K1515, K1453, K1454, K1496, K1498, K1508, K1509, K1513, K1516, A887, A895, A900, A901, A906, A907, A894, A896, A903, A902, A897
- Pfade: 0
- Tokens ein/aus: 8742 / 282
- Kosten: 0.783 Cent
- Latenz: 3.0 s

## Frage 5: Historisch gegen aktuell

**Frage:** Welche Zulieferer haben Tesla früher beliefert und welche liefern heute?

### RAG

> **Kurzantwort:** Früher wird in den Quellen vor allem **L&F Co.** als Teslas Lieferkettenpartner genannt; heute werden **CATL** und **BYD** als aktuelle Lieferanten für Teslas Megapack-Systeme genannt, und **LG Energy Solution** soll bzw. soll künftig LFP-Zellen für Tesla liefern.  
>
> **Belege:**
> - Tesla nannte **L&F Co.** als „4680 supply chain partner“; der Konzern schrieb später sein „cathode supply deal with Tesla“ nahezu vollständig ab [A876].
> - Teslas **Megapack 3** wird laut Quelle aktuell mit LFP-Batterien von Herstellern wie **CATL** und **BYD** betrieben [A882].
> - **LG Energy Solution** und Tesla haben laut Quelle eine Vereinbarung über die Produktion von **LFP-Zellen** für Teslas Energiespeicher/ Megapack-3-Produktion in Houston geschlossen [A882].
> - In einer weiteren Quelle heißt es, Tesla vertiefe die Partnerschaft mit **LG Energy Solution** für eine große inländische Batterieversorgung; die Zellen sollen primär Teslas Megapack-3-Produktion versorgen [A880].
>
> **Nicht belegt:** Ob es darüber hinaus weitere frühere oder heutige Tesla-Zulieferer gibt, geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 8
- context_ids: A859, A860, A895, A878, A882, A876, A880, A879
- Pfade: 0
- Tokens ein/aus: 5206 / 632
- Kosten: 0.519 Cent
- Latenz: 5.1 s

### Graph

> **Kurzantwort:** Früher wurden Tesla in den Quellen vor allem von Panasonic und LG Energy Solution beliefert; historisch ist auch L&F als Zulieferer für 4680-Material genannt. Heute liefern laut Kontext weiterhin LG Energy Solution und Panasonic, während CATL nur **unscharf belegt** als Lieferant erscheint.
>
> **Belege:**
> - Historisch belieferte Panasonic Tesla mit 21700-Zellen; diese werden im Kontext als früherer Lieferant genannt [K1433], [K1434].
> - Historisch belieferte LG Energy Solution Tesla mit den 5M-/21700-basierten Packs, die durch Teslas 4680-Packs ersetzt wurden [K1430], [K1462].
> - Historisch lieferte L&F cathode materials an Tesla für 4680-Zellproduktion [K1413].
> - Aktuell liefern weiterhin LG Energy Solution und Panasonic an Tesla; beide werden als Partner genannt, deren Packs Tesla in Europa ersetzt bzw. testet [K1430], [K1431].
> - CATL ist als Lieferant für Tesla nur **unscharf belegt** („includes CATL and BYD“) [K1476].
>
> **Nicht belegt:** Ob es noch weitere aktuelle Tesla-Zulieferer gibt, geht aus den untersuchten Quellen nicht vollständig hervor.

- Kontexte: 32
- context_ids: K1410, K1411, K1412, K1413, K1430, K1431, K1432, K1433, K1434, K1440, K1441, K1446, K1447, K1462, K1463, K1476, K1477, K1414, K1415, K1418, A856, A857, A872, A873, A876, A877, A880, A882, A859, A860, A895, A878
- Pfade: 0
- Tokens ein/aus: 10471 / 365
- Kosten: 0.483 Cent
- Latenz: 3.1 s

## Frage 6: Bestandsfrage über mehrere Quellen

**Frage:** Welche Beteiligungen halten Autohersteller an Zellherstellern?

### RAG

> **Kurzantwort:** Volkswagen hält eine Beteiligung an Gotion; laut Quelle hat VW 2020 eine Beteiligung erworben und ist der größte Anteilseigner von Gotion. Weitere Beteiligungen von Autoherstellern an Zellherstellern werden in den untersuchten Quellen nicht konkret genannt.
>
> **Belege:**
> - Volkswagen nahm 2020 eine Beteiligung an Gotion und ist nach der Quelle dessen größter Anteilseigner. [A879]
> - VW und Gotion haben ihre Zusammenarbeit später in mehreren Joint Ventures mit PowerCo vertieft; das sind gemeinsame Projektbeteiligungen, aber keine weitere eigenständige Beteiligung eines Autoherstellers an einem anderen Zellhersteller. [A878]
> - BMW wird im Kontext als Kunde bzw. Partner von CATL und Solid Power beschrieben, nicht als Anteilseigner eines Zellherstellers. [A859]
>
> **Nicht belegt:** Ob neben VW noch andere Autohersteller direkte Beteiligungen an Zellherstellern halten, geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 8
- context_ids: A859, A860, A893, A894, A878, A879, A895, A886
- Pfade: 0
- Tokens ein/aus: 5518 / 428
- Kosten: 0.486 Cent
- Latenz: 3.4 s

### Graph

> **Kurzantwort:** Aus dem Kontext sind Beteiligungen von Volkswagen an Zellherstellern belegt: Volkswagen hält bzw. erwirbt Anteile an Gotion und hat 100 Mio. US-Dollar in QuantumScape investiert. Weitere Beteiligungen von Autoherstellern an Zellherstellern werden in den Quellen nicht genannt.
>
> **Belege:**
> - Volkswagen will 49 % an einem Gotion-Werk in Valencia halten; die Vereinbarung sieht eine gemeinsame Führung mit PowerCo vor [A870].
> - Volkswagen plant außerdem, bis 2030 etwa 535 Mio. US-Dollar für einen 49%-Anteil an einem Gotion-Werk in der Slowakei auszugeben [A881].
> - Volkswagen hat laut Quelle auch den Verkauf eines 5,3%-Anteils an Gotion vereinbart; zugleich heißt es, VW sei Gotions größter Aktionär [A870].
> - Volkswagen hat 100 Mio. US-Dollar in QuantumScape investiert [K1421].
> - BMWs Kontakt zu Solid Power ist als „Schulterschluss“/Kooperation belegt, nicht als Beteiligung [K1422].

- Kontexte: 31
- context_ids: K1410, K1411, K1412, K1413, K1414, K1418, K1421, K1422, K1423, K1425, K1426, K1427, K1428, K1430, K1431, K1432, K1433, K1434, K1435, K1437, A856, A857, A859, A860, A870, A881, A871, A872, A893, A894, A878
- Pfade: 0
- Tokens ein/aus: 9893 / 313
- Kosten: 0.931 Cent
- Latenz: 6.0 s

## Übersicht

| Nr | Typ | Modus | #Kontexte | #Pfade | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 0 | 5383/347 | 0.560 | 3.6 | |
| 1 | Direkte Beziehung | graph | 32 | 0 | 10393/375 | 0.948 | 3.2 | |
| 2 | Gemeinsamer Zulieferer | rag | 8 | 0 | 5037/446 | 0.579 | 3.3 | |
| 2 | Gemeinsamer Zulieferer | graph | 31 | 1 | 10321/243 | 0.883 | 3.9 | |
| 3 | Indirekte Verbindung ohne direkte Kante | rag | 8 | 0 | 4718/180 | 0.435 | 2.5 | |
| 3 | Indirekte Verbindung ohne direkte Kante | graph | 31 | 1 | 9653/195 | 0.812 | 2.2 | |
| 4 | Paar ohne Verbindung in den Quellen | rag | 8 | 0 | 4744/224 | 0.457 | 2.3 | |
| 4 | Paar ohne Verbindung in den Quellen | graph | 30 | 0 | 8742/282 | 0.783 | 3.0 | |
| 5 | Historisch gegen aktuell | rag | 8 | 0 | 5206/632 | 0.519 | 5.1 | |
| 5 | Historisch gegen aktuell | graph | 32 | 0 | 10471/365 | 0.483 | 3.1 | |
| 6 | Bestandsfrage über mehrere Quellen | rag | 8 | 0 | 5518/428 | 0.486 | 3.4 | |
| 6 | Bestandsfrage über mehrere Quellen | graph | 31 | 0 | 9893/313 | 0.931 | 6.0 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 3.035 | 8.0 | 5101 | 376 | 0.506 | 3.4 |
| graph | 4.841 | 31.2 | 9912 | 296 | 0.807 | 3.6 |

Gesamtkosten dieses Laufs: 7.875 Cent

## Beobachtungen

Jede Einschätzung ist gegen die zitierten Abschnitte geprüft (Stichprobe: A859, A870, A872, A876, A879, A880, A881, A882, A895 sowie die Belege der Kanten K1414, K1421, K1430, K1431, K1469, K1471, K1476, K1507).

| Nr | Typ | RAG | Graph |
|---|---|---|---|
| 1 | Direkt | korrekt | korrekt |
| 2 | Gemeinsamer Zulieferer | falsch | korrekt |
| 3 | Indirekte Verbindung | teilweise | teilweise |
| 4 | Paar ohne Verbindung | korrekt | korrekt |
| 5 | Historisch gegen aktuell | teilweise | falsch |
| 6 | Bestandsfrage | teilweise | teilweise |

Zählung: RAG 2 korrekt, 3 teilweise, 1 falsch. Graph 3 korrekt, 2 teilweise, 1 falsch.

**Frage 1, direkt.** RAG: LG Energy Solution (Liefervertrag über LFP-Zellen, A882, A880), CATL und BYD (Megapack 3, A882) stimmen mit den Quellen überein, Panasonic fehlt. Graph: zusätzlich Panasonic und LG über K1430 und K1431. Beide Kanten belegen aber nur den Satz, dass Tesla Packs der Partner LG und Panasonic ersetzt, die Antwort steht im Präsens. CATL und BYD sind korrekt als unscharf gekennzeichnet. Beide Antworten tragen, der Graph ist vollständiger und im Zeitbezug etwas ungenau.

**Frage 2, gemeinsamer Zulieferer.** RAG sagt, kein Zellhersteller werde für BMW und Tesla belegt. Das ist falsch: CATL liefert an BMW (A859) und speist Teslas Megapack 3 (A882). A882 wurde in diesem Lauf nicht geholt. Dazu kommt ein nicht belegter Beleg: Die Aussage, die Branche vermute einen Samsung-SDI-Großauftrag für „Tesla“ (A895), steht nicht in A895, dort geht es um Hyundai, Genesis GV90 und Volkswagen. Das ist die klarste Halluzination dieser Auswertung. Graph: CATL, mit Pfad BMW ← CATL → Tesla, Tesla-Seite korrekt als unscharf markiert. Hier zeigt der Graph den deutlichsten Vorteil.

**Frage 3, indirekte Verbindung.** RAG: „keine direkte Beziehung, Tesla in den Abschnitten nicht erwähnt“. Das ist ehrlich, trifft aber nicht die Frage nach dem Zusammenhang. Graph nennt den Pfad Tesla ← LG Energy Solution → LFP cells ← PowerCo SE → Volkswagen. Jede Kante ist belegt (K1430, K1471, K1469, K1442), die Kette läuft aber über den Allgemeinbegriff „LFP cells“. Das ist formal richtig, inhaltlich dünn: Beide Hersteller kaufen oder fertigen LFP-Zellen, mehr sagt die Kette nicht. In `docs/eval_v2.md` war der Pfad über CATL zwischen BMW und Volkswagen aussagekräftiger. Die Antwort kennzeichnet die Kette immerhin als „Lieferbeziehungen und Technologiebezug, keine direkte Beziehung“.

**Frage 4, Paar ohne Verbindung.** Beide Modi sagen richtig, dass keine Beziehung belegt ist, und nennen die jeweils getrennten Nachbarn (Stellantis: ACC, Mercedes-Benz, TotalEnergies, Factorial; Hyundai: Samsung SDI, SK On, LG). Der Graph liefert mit Nachbarlisten mehr Begründung, kostet aber das 1,7-Fache.

**Frage 5, historisch gegen aktuell.** Hier war der Graph diesmal schlechter. Obwohl nun zehn Kanten mit `historisch` existieren, ordnet er die Zeit falsch zu: „Aktuell liefern weiterhin LG Energy Solution und Panasonic“. Die Quelle (A872) sagt das Gegenteil, Tesla ersetzt deren Packs in einigen europäischen Model Y durch eigene 4680-Packs. Außerdem nennt der Graph Panasonic als früheren Lieferanten der 21700-Zellen, die Quelle nennt dafür LG Energy Solution (K1433 belegt keine Panasonic-Lieferung). Die tatsächlich aktuelle Lage (LG Lansing LFP, CATL und BYD für Megapack) fehlt im Gegenwartsteil. RAG: L&F früher (A876, ein Kathodenlieferant, kein Zellhersteller), heute CATL, BYD und LG über A882 und A880. Die Gegenwart stimmt, die Vergangenheit ist dünn (LG und Panasonic als frühere Packlieferanten fehlen). Teilweise.

**Frage 6, Bestand.** RAG: Volkswagen an Gotion, größter Anteilseigner (A879, korrekt). Es fehlen QuantumScape, die Slowakei und ACC. Graph: QuantumScape (K1421, korrekt), Slowakei 49 Prozent (A881, korrekt), Verkauf von 5,3 Prozent Gotion (A870, korrekt). Fehler: „Volkswagen will 49 % an einem Gotion-Werk in Valencia halten“. In A870 kauft Gotion 49 Prozent von Volkswagens Werk in Sagunto, die Richtung ist vertauscht. In beiden Antworten fehlt ACC (Stellantis, Mercedes-Benz und TotalEnergies als Gesellschafter). Im Graph ist die Kante umgekehrt gespeichert (K1507 bis K1509: „ACC besitzt Beteiligung Stellantis“), die Antwort hat sie deshalb nicht verwendet.

## Kurzfazit zur Leitfrage im Vergleich zu `docs/eval_v2.md`

Leitfrage: Bringt die Kantenstruktur gegenüber reiner Textsuche einen Vorteil, besonders bei Beziehungen über mehrere Einträge?

- **Bleibt:** Bei Beziehungen über mehrere Abschnitte (Frage 2, gemeinsamer Zulieferer) ist der Graph klar besser. Er fand CATL, RAG verneinte die Verbindung und brachte zusätzlich einen nicht belegten Beleg. Bei Fehlt-Fällen (Frage 4) und Einzelfakten (Frage 1) sind beide gleich gut, der Graph kostet 1,5 bis 1,7 Mal so viel (Mittel 0,81 gegen 0,51 Cent, V2: 0,85 gegen 0,54).
- **Besser als V2:** Pfade werden auch bei einem Paar ohne direkte Kante gefunden und von der Antwort verwendet (Frage 2 und 3, je ein Pfad). Der Pfad bei Frage 2 ist inhaltlich stark. Die Antworten kennzeichnen unscharfe Kanten sauber und trennen Pfade von direkten Beziehungen.
- **Schlechter oder offen:** Der Graph hat diesmal in Frage 5 einen Zeitfehler und in Frage 6 eine vertauschte Richtung, obwohl die Kanten mit Zeitbezug vorhanden waren. Pfade können formal korrekt und inhaltlich dünn sein (Frage 3 über „LFP cells“). Gesamt: Graph 3 korrekt, 2 teilweise, 1 falsch gegen V2 mit 4, 2, 0. RAG 2, 3, 1 gegen 3, 2, 1. Der Abstand ist kleiner geworden, die Untersuchung ist aber eine andere (74 bis 92 Kanten statt 112, andere Fragen), die Zahlen sind nicht direkt vergleichbar.
- **Prompt A-V4.2:** Keine der sechs Graph-Antworten hat Pfade erfunden oder Pfadrichtungen vertauscht. Die beiden Fehler liegen im Zeit- und Eigentumsteil. Ob A-V4.2 hier einen Einfluss hatte, lässt sich mit einem Lauf nicht trennen.
- **Kernnetz-Daten:** Die Untersuchung hat 88 Entitäten und 74 Kanten vor der Erweiterung, danach 128 und 92, mit 5 Komponenten und 69 Prozent in der größten. Sie ist dicht um Tesla und Gotion/PowerCo, aber BMW (3 Kanten) und Mercedes-Benz (3) sind dünn. Das schwächt Fragen zu diesen Herstellern, Frage 1 und 2 profitierten vom dichten Tesla-Umfeld.
- **Zusammenführung:** `resolve` fand 0 Zusammenführungen. Offensichtliche Dubletten blieben: Daimler und Mercedes-Benz (CATL liefert an „Daimler“, der Pfad zu Mercedes-Benz fehlt deshalb), PowerCo SE, PowerCo battery subsidiary und PowerCo Salzgitter, mehrere Valencia-Knoten, LG, LG Chem und LG Energy Solution, Factorial Energy und Factorial Electrolyte System Technology. Frage 3 und 6 wären mit sauberer Zusammenführung vollständiger gewesen. Die Zusammenführung ist konservativ gewählt, das ist ein Zielkonflikt, keine Fehlfunktion.

## Grenzen

- Ein Lauf je Frage und Modus, die Modelle sind nicht deterministisch. Ein Unterschied von einer Antwort kann Zufall sein, sechs Fragen sind keine belastbare Stichprobe.
- Selbstbewertung der KI, stichprobenartig gegen die zitierten Abschnitte und Kanten. Vollständigkeit wurde nur gegen die geholten Abschnitte und Kanten beurteilt, nicht gegen die Quellen insgesamt. Dorians Bewertung steht aus.
- Die Fragen wurden von derselben KI passend zu den Daten gewählt (Pfade vorab geprüft), das begünstigt den Graph bei den Pfadfragen.
- Die Untersuchung unterscheidet sich von der in V2 (neue Suche, andere Quellen), ein Vergleich der Zahlen zeigt nur eine Tendenz.
- Kosten sind die gespeicherten Kosten je Frage.
