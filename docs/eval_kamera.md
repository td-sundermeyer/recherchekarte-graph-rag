# Auswertung RAG gegen Graph (vorläufig)

- Datum: 2026-10-04
- Untersuchung: 14
- Untersuchungsfrage: Welche Hersteller liefern Kamerasensoren für die Smartphones von Apple, Samsung, Xiaomi und Google?
- Kennzahlen: 13 von 20 Quellen gelesen, 36 Abschnitte, 99 Entitäten, 50 Kanten (belegt 34, unscharf 12, unbelegt 5), Gate-Zitatquote 0.902
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V2
- Status: vorläufig, Demo-Thema steht noch nicht fest. Spalte „Korrekt? (Dorian)“ füllt Dorian aus.

## Frage 1: Direkte Beziehung

**Frage:** Welche Kamerasensoren stellt Samsung her?

### RAG

> - Im Kontext werden folgende Samsung-Kamerasensoren genannt: ISOCELL HP1, ISOCELL HP2, ISOCELL HP3, ISOCELL HP6, ISOCELL HP9 und ISOCELL HPC. [A393][A386][A380]
> - Historisch: Der ISOCELL HP1 wurde als erster 200-MP-Smartphone-Bildsensor von Samsung im September 2021 eingeführt. [A393]
> - Historisch bis aktuell im Kontext: Der ISOCELL HP2 wird als 200-MP-Hauptsensor der Galaxy-Ultra-Modelle seit dem Galaxy S23 Ultra genannt und auch für S24 Ultra, S25 Ultra und S26 Ultra erwähnt. [A392][A393]
> - Historisch: Der ISOCELL HP3 wird als Samsung-Sensor von 2022 genannt. [A393]
> - Historisch: Der ISOCELL HP9 wird als 2024er Samsung-Sensor genannt, speziell als 200-MP-Telefoto-Sensor. [A393]
> - Aktuell/kommend im Kontext: Der ISOCELL HPC wurde von Samsung angekündigt/entwickelt und als 200-MP-Sensor beschrieben. [A380][A392]
> - Aktuell/kommend im Kontext: Der ISOCELL HP6 wird als neuer 200-MP-Sensor beschrieben, den Samsung speziell für das Galaxy S27 Ultra entwickelt. [A386]

- Kontexte: 8
- context_ids: A386, A382, A388, A380, A392, A391, A393, A368
- Tokens ein/aus: 5833 / 399
- Kosten: 0.617 Cent
- Latenz: 4.1 s

### Graph

> - Samsung stellt den ISOCELL HPC 200MP camera sensor her. [K355]
> - Samsung stellt den ISOCELL HP1 her; dieser wurde im September 2021 eingeführt. [K378]
> - Samsung stellt den ISOCELL HP6 her bzw. entwickelt ihn laut den Quellen für das Galaxy S27 Ultra. [K367][A386]
> - Samsung stellt den Samsung JN5 ultra-wide lens her. [K362]
> - Samsung stellt die Samsung JN5 telephoto camera her. [K363]
> - Samsung stellt die Samsung HPE periscope telephoto camera her. [K364]

- Kontexte: 20
- context_ids: K355, K359, K360, K362, K363, K364, K367, K377, K378, K389, K391, K356, K365, A380, A382, A383, A386, A393, A388, A392
- Tokens ein/aus: 6526 / 187
- Kosten: 0.574 Cent
- Latenz: 2.1 s

## Frage 2: Mehrere Stationen

**Frage:** Welche Smartphone-Hersteller nutzen Sensoren von Sony oder Samsung?

### RAG

> - **Samsung** nutzt eigene **ISOCELL-Sensoren**; im Kontext werden der **ISOCELL HP6** für das Galaxy S27 Ultra und der **ISOCELL HP2** für das Galaxy S23 Ultra genannt. [A386]
> - **Vivo** nutzt einen **Sony LYTIA 901-Sensor** für die Hauptkamera des X300 Ultra. [A387]

- Kontexte: 8
- context_ids: A386, A370, A372, A369, A388, A387, A368, A371
- Tokens ein/aus: 7452 / 202
- Kosten: 0.650 Cent
- Latenz: 2.1 s

### Graph

> - **Samsung** nutzt bzw. produziert eigene Sensoren wie den **ISOCELL HPC** und den **ISOCELL HP1**. [A380][K378]  
> - **Xiaomi** wird in einem Leak mit **Samsung JN5**- und **Samsung HPE**-Kamerasensoren genannt. [A383][K362][K363][K364]  
> - **OPPO** wird als Kandidat für das Debüt des **Samsung ISOCELL HPC** genannt; ein Bericht spricht zudem davon, dass OPPO sich bei künftigen Flagships stärker auf **Samsung 200MP-Sensoren** und weg von **Sony-Sensoren** orientieren könnte. [A393]  
> - **Vivo** wird ebenfalls als potenzieller früher Träger des **Samsung ISOCELL HPC** genannt. [A393]

- Kontexte: 23
- context_ids: K355, K359, K360, K362, K363, K364, K367, K377, K378, K389, K391, K356, K365, A380, A382, A383, A386, A393, A388, A392, A370, A372, A369
- Tokens ein/aus: 9297 / 429
- Kosten: 0.458 Cent
- Latenz: 5.6 s

## Frage 3: Keine belegte Beziehung

**Frage:** Liefert Sony Kamerasensoren an Apple?

### RAG

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 8
- context_ids: A386, A388, A387, A372, A394, A370, A382, A368
- Tokens ein/aus: 6408 / 96
- Kosten: 0.524 Cent
- Latenz: 1.5 s

### Graph

> In den untersuchten Quellen wurde keine direkte Beziehung zwischen Sony und Apple gefunden.

- Kontexte: 6
- context_ids: K388, A388, A386, A387, A372, A394
- Tokens ein/aus: 3797 / 149
- Kosten: 0.352 Cent
- Latenz: 1.9 s

## Frage 4: Historisch gegen aktuell

**Frage:** Welche Sensoren von Samsung sind älter und welche aktuell?

### RAG

> - **Älter / bisher genutzt:** ISOCELL **HP2** – laut Kontext seit dem Galaxy S23 Ultra als Hauptkamera-Sensor verwendet und auch in S24 Ultra, S25 Ultra und S26 Ultra eingesetzt. [A386][A393]  
> - **Aktuell / neu vorgestellt:** ISOCELL **HPC** – der Sensor wurde von Samsung angekündigt; er ist laut Kontext in **Massenproduktion** und damit aktuell verfügbar/aktuell. [A380]  
> - **Aktuell / in Entwicklung:** ISOCELL **HP6** – für das Galaxy S27 Ultra entwickelt, laut Kontext aber **noch nicht offiziell bestätigt** und bisher nur als Leak beschrieben. [A386]

- Kontexte: 8
- context_ids: A386, A370, A382, A380, A369, A393, A368, A371
- Tokens ein/aus: 7326 / 235
- Kosten: 0.534 Cent
- Latenz: 2.9 s

### Graph

> - **Aktuell**: Der **ISOCELL HPC** ist Samsungs aktueller 200MP-Sensor; er wurde angekündigt und befindet sich laut Kontext in der Massenproduktion. [A380]  
> - **Älter / historisch**: Der **ISOCELL HP1** wurde bereits im September 2021 als erster 200MP-Smartphone-Bildsensor vorgestellt. [K378]  
> - **Älter / historisch**: Der **ISOCELL HP2** wird im Kontext als früherer bzw. bislang genutzter 200MP-Sensor genannt; er kam in den Galaxy-S23/S24/S25/S26-Ultra-Modellen zum Einsatz. [A393]  
> - **Aktuell, aber unscharf belegt**: Für das Galaxy S27 Ultra wird ein **ISOCELL HP6** als neuer 200MP-Sensor beschrieben, der auf dem HPC basieren soll; offiziell bestätigt ist das laut Kontext nicht. [A386]

- Kontexte: 22
- context_ids: K355, K359, K360, K362, K363, K364, K367, K377, K378, K389, K391, K356, K365, A380, A382, A383, A386, A393, A388, A392, A370, A369
- Tokens ein/aus: 8568 / 518
- Kosten: 0.409 Cent
- Latenz: 4.1 s

## Frage 5: Folgefrage auf den Bestand

**Frage:** Welche der vier Smartphone-Hersteller aus der Untersuchungsfrage haben in den Daten keinen belegten Sensorlieferanten?

### RAG

> - Samsung hat einen belegten Sensorlieferanten bzw. einen von Samsung entwickelten Sensorsensor („ISOCELL HP6“/„ISOCELL HPC“). [A386][A392]
> - Für Apple ist im bereitgestellten Kontext kein Sensorlieferant belegt. [A388]
> - Für Xiaomi ist im bereitgestellten Kontext kein Sensorlieferant belegt. [A388]
> - Zu Google enthält der bereitgestellte Kontext keinen belegten Sensorlieferanten. [A388]

- Kontexte: 8
- context_ids: A372, A370, A368, A371, A369, A386, A392, A388
- Tokens ein/aus: 7394 / 719
- Kosten: 0.878 Cent
- Latenz: 5.2 s

### Graph

> - **Google** hat in den Daten **keinen belegten Sensorlieferanten**. [A376]
> - **Apple** hat in den Daten **keinen belegten Sensorlieferanten**. [A388]
> - **Samsung** hat in den Daten **keinen belegten Sensorlieferanten**. [A368][A370][A371]
> - **Xiaomi** hat dagegen einen belegten Sensorlieferanten in den Daten: In den Kameraangaben werden **Samsung JN5** und **Samsung HPE** als Sensorspezifikationen genannt. [A383][A381]

- Kontexte: 18
- context_ids: K354, K357, K358, K361, K372, K373, K388, K352, A376, A381, A383, A388, A373, A372, A370, A368, A371, A369
- Tokens ein/aus: 9482 / 329
- Kosten: 0.892 Cent
- Latenz: 4.4 s

## Übersicht

| Nr | Typ | Modus | #Kontexte | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 5833/399 | 0.617 | 4.1 | |
| 1 | Direkte Beziehung | graph | 20 | 6526/187 | 0.574 | 2.1 | |
| 2 | Mehrere Stationen | rag | 8 | 7452/202 | 0.650 | 2.1 | |
| 2 | Mehrere Stationen | graph | 23 | 9297/429 | 0.458 | 5.6 | |
| 3 | Keine belegte Beziehung | rag | 8 | 6408/96 | 0.524 | 1.5 | |
| 3 | Keine belegte Beziehung | graph | 6 | 3797/149 | 0.352 | 1.9 | |
| 4 | Historisch gegen aktuell | rag | 8 | 7326/235 | 0.534 | 2.9 | |
| 4 | Historisch gegen aktuell | graph | 22 | 8568/518 | 0.409 | 4.1 | |
| 5 | Folgefrage auf den Bestand | rag | 8 | 7394/719 | 0.878 | 5.2 | |
| 5 | Folgefrage auf den Bestand | graph | 18 | 9482/329 | 0.892 | 4.4 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 3.203 | 8.0 | 6883 | 330 | 0.641 | 3.2 |
| graph | 2.685 | 17.8 | 7534 | 322 | 0.537 | 3.6 |

Gesamtkosten dieses Laufs: 5.888 Cent

## Beobachtungen (automatisch, vorläufig)

Stichprobe: jede Aussage gegen die zitierten Kanten (K) und Abschnitte (A) geprüft. Datenbasis: 50 Kanten, davon 5 unbelegt, 36 Abschnitte, überwiegend Meldungen und Leaks. Wichtig für die Auswertung: Die Daten enthalten keine Kante von einem Sensorhersteller (Sony, Samsung, OmniVision) zu Apple oder Google. Apple und Google erscheinen nur mit Funktionen (Dolby Vision, Gemini). Es gibt nur zwei historische Kanten (K378 ISOCELL HP1, Samsung rolling shutter), Frage 4 fragt daher nach der zeitlichen Entwicklung der Samsung Sensoren und nicht nach einem Wechsel des Zulieferers. Ein Lauf, fünf Fragen, Selbstbewertung durch die KI, keine belastbare Statistik.

**Frage 1, direkte Beziehung.** RAG nennt sechs Samsung Sensoren (HP1, HP2, HP3, HP6, HP9, HPC), alle in A393, A386 oder A380 gedeckt, auch die Jahreszahlen (HP1 2021, HP3 2022, HP9 2024). Der HP6 ist in A386 ein Leak („laut Leaks", „bleibt offen"), RAG nennt ihn „neu beschrieben", ohne den Leakstatus zu betonen. Graph nennt nur HPC, HP1, HP6 und drei weitere Objekte (K362 bis K364: „JN5 ultra-wide lens", „JN5 telephoto camera", „HPE periscope telephoto camera") und schreibt „Samsung stellt ... her". Das Zitat lautet „It could be accompanied by ...", also eine Vermutung aus einem Leak zu einem Xiaomi Gerät; die Kante ist als „belegt" geführt, weil das Zitat im Text steht, nicht weil die Aussage bestätigt ist. Das ist eine Überdehnung im Graph. HP2, HP3 und HP9 fehlen im Graph (HP2 nur in den Kanten K394 bis K396, Status unbelegt).

**Frage 2, mehrere Stationen.** RAG nennt Samsung (HP6, HP2) und Vivo mit Sony LYTIA 901 (A387 deckt das, Kante K384 ist unscharf). Xiaomi und Oppo fehlen. Graph nennt Samsung, Xiaomi (Leak mit JN5 und HPE, als Leak formuliert, A383), Oppo und Vivo (Samsung HPC als Kandidat, A393, als Kandidat formuliert) und den Bericht, dass Oppo sich von Sony ab und Samsung zuwendet (K380, A393, mit dem Hinweis, dass keine offizielle Partnerschaft angekündigt ist). Nicht genannt im Graph: Vivo mit Sony LYTIA 901 und LYT828 (K374, K384) und Xiaomi 16 Pro Max mit SmartSens 590 „ditching Sony" (K351). Beide Antworten sind unvollständig, der Graph hedgt Leaks genauer.

**Frage 3, keine belegte Beziehung.** Beide Modi antworten mit dem Fehlt-Satz, der Graph nennt zusätzlich „zwischen Sony und Apple". In den Abschnitten steht kein Satz, der Sony und Apple verbindet (Textsuche über alle 36 Abschnitte). Korrekt, nichts erfunden.

**Frage 4, zeitliche Entwicklung (keine historischen Lieferkanten vorhanden).** RAG: HP2 „älter, seit S23 Ultra, auch S24 bis S26 Ultra" (A393 deckt das), HPC „in Massenproduktion" (A380), HP6 „Leak, nicht bestätigt" (A386). HP1 (2021) fehlt. Graph: HPC aktuell, HP1 und HP2 historisch, HP6 „aktuell, aber unscharf belegt". Bei HP6 stimmt „basiert auf HPC" mit dem Leak (A386 „soll technisch auf dem ISOCELL HPC basieren"), „aktuell" ist für einen unbestätigten Leak Sensor irreführend. Die Einordnung von HP2 als „historisch" ist problematisch, A393 nennt ihn auch im S26 Ultra. Der Graph hat hier keinen erkennbaren Vorteil, die Kantenlage gibt keine Entwicklung her.

**Frage 5, Folgefrage auf den Bestand.** Beide Modi sagen, dass Apple und Google keinen belegten Sensorlieferanten haben, das stimmt mit den Daten überein. Die Zitate (RAG A388, Graph A376 und A388) sind allerdings Abschnitte, in denen etwas nicht steht, eine Abwesenheit lässt sich nicht zitieren. RAG sagt zusätzlich, Xiaomi habe keinen belegten Lieferanten; das übersieht K351 (SmartSens 590) und den Leak in A383. Graph sagt, Samsung habe keinen belegten Sensorlieferanten, und zitiert dafür A368, A370, A371, in denen davon nichts steht (Abschnitte zum Galaxy Z Fold 8); Samsung ist Eigenhersteller, die Aussage ist plausibel, aber nicht belegt. Für Xiaomi nennt Graph „Samsung JN5 und HPE" als belegten Sensorlieferanten, das ist eine Leak Vermutung (A383 „could be accompanied") und damit zu stark formuliert. Beide Antworten sind teilweise falsch, auf verschiedene Weise.

**Zusammenfassung.** Erfundene Aussagen: keine harten gefunden. Überdehnungen im Graph: Leak Vermutungen als belegte Lieferbeziehung (Frage 1 und 5), „aktuell" bei HP6 (Frage 4), Samsung Zitate ohne Deckung (Frage 5). Überdehnung RAG: HP6 ohne Leakhinweis (Frage 1). Fehlt-Satz: korrekt bei Frage 3. Die Datenlage bestimmt das Ergebnis stärker als der Modus: ohne Kanten zu Apple und Google gibt es für den Graphen nichts zu verbinden. Kosten im Mittel RAG 0,641 Cent, Graph 0,537 Cent, Latenz 3,2 gegen 3,6 Sekunden.
