# Auswertung RAG gegen Graph (vorläufig)

- Datum: 2026-10-04
- Untersuchung: 1
- Untersuchungsfrage: Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz, Tesla und Stellantis?
- Kennzahlen: 9 von 10 Quellen gelesen, 16 Abschnitte, 27 Entitäten, 19 Kanten (belegt 17, unscharf 2, unbelegt 1), Gate-Zitatquote 0.95
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V2
- Status: vorläufig, Demo-Thema steht noch nicht fest. Spalte „Korrekt? (Dorian)“ füllt Dorian aus.

## Frage 1: Direkte Beziehung

**Frage:** Welche Zellhersteller beliefern BMW?

### RAG

> - CATL beliefert BMW mit Lithium-Ionen-Batterien. [A16]
> - LG Energy Solution beliefert BMW mit Lithium-Ionen-Batterien. [A16]
> - Panasonic beliefert BMW mit Lithium-Ionen-Batterien. [A16]

- Kontexte: 8
- context_ids: A14, A13, A15, A12, A11, A16, A6, A9
- Tokens ein/aus: 5103 / 229
- Kosten: 0.192 Cent
- Latenz: 3.1 s

### Graph

> - CATL beliefert BMW aktuell mit Lithium-Ionen-Batterien. [K5]
> - BYD beliefert BMW aktuell mit Lithium-Ionen-Batterien. [K11]
> - LG Energy Solution beliefert BMW aktuell mit Lithium-Ionen-Batterien. [K12]
> - Panasonic beliefert BMW aktuell mit Lithium-Ionen-Batterien. [K13]
> - Northvolt Zwei sollte BMW beliefern; das ist historisch und unklar belegt, da der Bau aktuell zum Stillstand gekommen ist. [K2][A13]

- Kontexte: 20
- context_ids: K2, K5, K11, K12, K13, K3, K7, K8, K9, K10, K14, K15, K16, K17, K18, A13, A15, A14, A12, A11
- Tokens ein/aus: 5538 / 203
- Kosten: 0.507 Cent
- Latenz: 1.9 s

## Frage 2: Mehrere Stationen

**Frage:** Welche Autohersteller teilen sich einen Zulieferer?

### RAG

> - **CATL** beliefert aktuell **Tesla, BMW und Volkswagen**; damit teilen sich diese drei Autohersteller diesen Zulieferer. [A15][A16]
> - **CATL** beliefert aktuell auch **BMW und Mercedes-Benz**; damit teilen sich **BMW** und **Mercedes-Benz** diesen Zulieferer. [A14]
> - **BYD**, **LG Energy Solution** und **Panasonic** beliefern aktuell **Tesla, BMW und Volkswagen**; damit teilen sich diese drei Autohersteller auch diese Zulieferer. [A15][A16]

- Kontexte: 8
- context_ids: A15, A12, A13, A14, A16, A11, A2, A6
- Tokens ein/aus: 4640 / 392
- Kosten: 0.524 Cent
- Latenz: 2.5 s

### Graph

> - **BMW, Tesla und Volkswagen** teilen sich laut Kontext mehrere Zulieferer: **CATL**, **BYD**, **LG Energy Solution** und **Panasonic** beliefern alle drei aktuell mit Lithium-Ionen-Batterien. [K5][K7][K8][K9][K10][K11][K12][K13][K14][K15][K16][K17]
> - **BMW und Mercedes-Benz** teilen sich ebenfalls **CATL** als Zulieferer; das ist **unscharf belegt**. [K18][A14]

- Kontexte: 21
- context_ids: K1, K2, K3, K5, K11, K12, K13, K18, K7, K8, K9, K10, K14, K15, K16, K17, A13, A15, A14, A12, A16
- Tokens ein/aus: 5561 / 230
- Kosten: 0.537 Cent
- Latenz: 2.9 s

## Frage 3: Keine belegte Beziehung

**Frage:** Beliefert Svolt Tesla?

### RAG

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 8
- context_ids: A13, A14, A15, A16, A12, A11, A4, A2
- Tokens ein/aus: 4724 / 139
- Kosten: 0.417 Cent
- Latenz: 1.5 s

### Graph

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 20
- context_ids: K4, K6, K7, K8, K9, K10, K5, K11, K12, K13, K14, K15, K16, K17, K18, A14, A15, A13, A16, A12
- Tokens ein/aus: 5454 / 77
- Kosten: 0.444 Cent
- Latenz: 1.2 s

## Frage 4: Historisch gegen aktuell

**Frage:** Was ist aus Northvolt geworden und für welche Autohersteller sollte Northvolt Zwei produzieren?

### RAG

> - **Northvolt**: Der Bau der Zellfabrik **Northvolt Zwei** ist aktuell zum Stillstand gekommen, weil Northvolt **insolvent** ist und mittlerweile vom US-Unternehmen **Lyten übernommen** wurde. [A13]
> - **Für welche Autohersteller sollte Northvolt Zwei produzieren?** Geplant waren unter anderem Zellen für **Volvo, BMW und VW**. [A13]

- Kontexte: 8
- context_ids: A14, A13, A16, A12, A15, A11, A6, A10
- Tokens ein/aus: 4956 / 153
- Kosten: 0.441 Cent
- Latenz: 1.4 s

### Graph

> - **Northvolt** ist laut Quelle **insolvent** und wurde **mittlerweile vom US-Unternehmen Lyten übernommen**; der Bau in Deutschland ist **aktuell zum Stillstand gekommen**. [A13]
> - **Northvolt Zwei** sollte **Zellen für Volvo, BMW und VW** produzieren. [K2][K3]

- Kontexte: 11
- context_ids: K2, K3, K5, K11, K12, K13, A13, A15, A14, A16, A12
- Tokens ein/aus: 4450 / 132
- Kosten: 0.393 Cent
- Latenz: 1.1 s

## Frage 5: Folgefrage auf den Bestand

**Frage:** Welche Tochterfirmen von Autoherstellern produzieren selbst Batterien?

### RAG

> - **PowerCo** ist die 2022 gegründete Tochterfirma des VW-Konzerns; am Standort **Salzgitter** soll die neue Zellfabrik liegen, mit perspektivisch rund 40 GWh Jahresproduktion. [A13]
> - **Deutsche Accumotive** ist eine hundertprozentige Tochter von **Mercedes-Benz** und fertigt in **Kamenz** wieder E-Auto-Batterien. [A13]
> - **ACC** produziert in **Kamenz** Akkus für Pkw und Nutzfahrzeuge, unter anderem für Mercedes-EQ-Modelle; im Kontext wird ACC dort als zweites Werk genannt. [A13]

- Kontexte: 8
- context_ids: A12, A15, A16, A13, A14, A11, A6, A2
- Tokens ein/aus: 4644 / 220
- Kosten: 0.447 Cent
- Latenz: 1.7 s

### Graph

> - **Deutsche Accumotive** – eine hundertprozentige Tochter von **Mercedes-Benz**; sie fertigt in Kamenz wieder **E-Auto-Batterien**. **Aktuell** [A13]
> - **Power-Co** – vom **VW-Konzern** 2022 gegründete Tochterfirma für das Batteriegeschäft; in Salzgitter soll eine neue Zellfabrik entstehen. Im Kontext ist das **historisch bzw. geplant**, eine laufende Produktion wird dort noch nicht genannt. [A13][K1]

- Kontexte: 21
- context_ids: K1, K2, K3, K5, K11, K12, K13, K18, K7, K8, K9, K10, K14, K15, K16, K17, A13, A15, A14, A12, A16
- Tokens ein/aus: 5565 / 446
- Kosten: 0.280 Cent
- Latenz: 5.8 s

## Übersicht

| Nr | Typ | Modus | #Kontexte | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 5103/229 | 0.192 | 3.1 | |
| 1 | Direkte Beziehung | graph | 20 | 5538/203 | 0.507 | 1.9 | |
| 2 | Mehrere Stationen | rag | 8 | 4640/392 | 0.524 | 2.5 | |
| 2 | Mehrere Stationen | graph | 21 | 5561/230 | 0.537 | 2.9 | |
| 3 | Keine belegte Beziehung | rag | 8 | 4724/139 | 0.417 | 1.5 | |
| 3 | Keine belegte Beziehung | graph | 20 | 5454/77 | 0.444 | 1.2 | |
| 4 | Historisch gegen aktuell | rag | 8 | 4956/153 | 0.441 | 1.4 | |
| 4 | Historisch gegen aktuell | graph | 11 | 4450/132 | 0.393 | 1.1 | |
| 5 | Folgefrage auf den Bestand | rag | 8 | 4644/220 | 0.447 | 1.7 | |
| 5 | Folgefrage auf den Bestand | graph | 21 | 5565/446 | 0.280 | 5.8 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 2.021 | 8.0 | 4813 | 227 | 0.404 | 2.0 |
| graph | 2.161 | 18.6 | 5314 | 218 | 0.432 | 2.6 |

Gesamtkosten dieses Laufs: 4.182 Cent

## Beobachtungen (automatisch, vorläufig)

Stichprobe: Aussagen gegen die zitierten Kanten (K) und Abschnitte (A) geprüft. Datenbasis ist klein: eine Quelle trägt fast alle Kanten (technik-einkauf.de, Abschnitte 13 bis 15), 16 Abschnitte insgesamt. Der Unterschied zwischen den Modi ist deshalb schwächer, als er bei größerem Bestand wäre. Fünf Fragen sind keine belastbare Statistik.

**Frage 1, direkte Beziehung.** RAG nennt CATL, LG, Panasonic und lässt BYD aus, obwohl derselbe Satz [A16] BYD nennt (unvollständig, nicht erfunden). Graph nennt alle vier, plus Northvolt Zwei als geplanten Lieferanten (K2). Beim Graph-Eintrag Northvolt Zwei steht „historisch und unklar belegt“: K2 hat Zeitbezug „unklar“ und Status „belegt“, „historisch“ ist eine Deutung des Modells aus A13. Der Graph-Modus liefert 20 Kontexte, davon viele für BMW irrelevant (K3, K7 bis K10, K14 bis K18), das Modell hat sie korrekt ignoriert.

**Frage 2, mehrere Stationen.** Beide Modi finden die gemeinsamen Zulieferer CATL, BYD, LG, Panasonic für Tesla, BMW, VW und CATL für BMW und Mercedes-Benz. Graph kennzeichnet CATL zu Mercedes-Benz korrekt als „unscharf belegt“ (K18), RAG tut das nicht, weil es keinen Status kennt. Keine echten Pfade (A → B → C) in beiden Antworten, nur gemeinsame Lieferanten. Graph hängt zwölf Verweise an einen Aufzählungspunkt, statt sie je Aussage zu setzen (Prompt-Regel nur halb eingehalten). Beide übersehen, dass BMW und VW sich auch Northvolt Zwei (K2, K3) teilen sollten.

**Frage 3, keine belegte Beziehung.** Beide Modi antworten exakt mit dem Fehlt-Satz, nichts erfunden. Hier ist der Fehlt-Satz richtig: Svolt hat in den Kanten nur Stellantis (K4), Tesla ist nur mit Microvast (K6), CATL, BYD, LG, Panasonic verbunden. Auch der Text A14 verbindet Svolt nicht mit Tesla. Kein Hinweis, dass Svolt Stellantis beliefert, weil nicht gefragt.

**Frage 4, historisch gegen aktuell.** Beide Modi inhaltlich gleich und durch A13 gedeckt (insolvent, von Lyten übernommen, Zellen für Volvo, BMW, VW). Graph belegt den zweiten Punkt zusätzlich mit Kanten K2, K3 (Volvo hat dort keine Kante, nur im Text). Der Satz zu Northvolt steht nur über A13, es gibt keine Kante zu Lyten oder Northvolt, die Übernahme steckt nur im Fließtext. Die Zeitangabe „aktuell zum Stillstand“ ist ein Quellenstand (Quelle von 2024), das Modell kennzeichnet es nicht als veraltet.

**Frage 5, Folgefrage auf den Bestand.** RAG nennt Power-Co (als „PowerCo“ geschrieben, Quelle: „Power-Co“), Deutsche Accumotive und ACC. Die dritte Aussage ist schwach gedeckt: A13 sagt nicht, dass ACC eine Tochter ist, und nennt Kamenz als zweites Werk; die Formulierung „im Kontext wird ACC dort als zweites Werk genannt“ ist ehrlich, aber die Aufnahme in eine Liste von Tochterfirmen ist eine Überdehnung. Graph nennt nur Power-Co und Deutsche Accumotive. Power-Co wird als „historisch bzw. geplant“ eingestuft: K1 trägt Zeitbezug „historisch“, weil die Gründung 2022 war, das ist ein Extraktionsfehler (Gründung ist kein Ende der Beziehung) und das Modell übernimmt ihn. Bei Deutsche Accumotive steht „Aktuell“ ohne Kantenverweis (die zugehörige Kante K19 ist „unbelegt“ und wurde nicht zitiert, das Modell stützt sich auf A13). Li-Tec (Daimler und Evonik, eingestellt) kommt in keiner Antwort vor, was bei „produzieren selbst“ vertretbar ist.

**Zusammenfassung.** Erfundene Aussagen: keine harten gefunden. Überdehnungen: ACC als Tochter (RAG, Frage 5), „historisch“ bei Power-Co (Graph, Folge eines Extraktionsfehlers). Fehlt-Satz: in Frage 3 korrekt und in keiner anderen Antwort fälschlich angehängt. Graph war bei Frage 1 vollständiger und kennzeichnet unscharfe Belege, RAG war bei Frage 4 und 5 gleichwertig. Latenz und Kosten liegen praktisch gleich (RAG 0,404 Cent, Graph 0,432 Cent je Frage), Graph schickt rund 10 Prozent mehr Eingabetokens (18,6 gegen 8 Kontexte). Hinweis: Die Kosten je Frage schwanken stärker als die Tokens (z. B. Frage 1 RAG 0,192 Cent bei 5103 Tokens, Frage 3 RAG 0,417 Cent bei 4724 Tokens). Ursache nicht geprüft, vermutlich zwischengespeicherte Eingabetokens oder der zusätzliche Aufruf zur Entitätszuordnung; die Tokenzahlen oben enthalten nur den Antwortaufruf, die Kosten dagegen alle Aufrufe der Frage (Embedding und ggf. Entitätszuordnung).

