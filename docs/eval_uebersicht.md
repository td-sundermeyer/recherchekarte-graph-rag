# Übersicht: RAG gegen Graph, drei Themen

- Datum: 2026-10-04, ein Lauf je Frage und Modus, Antwort-Prompt V2, Modell gpt-5.4-mini
- Quelle der Zahlen: Tabelle `questions` der Datenbank (identisch mit `docs/eval_batterie.md`, `docs/eval_tsmc.md`, `docs/eval_kamera.md`), Fragen in `scripts/questions_*.json`
- Spalte „Einschätzung (KI)“ ist eine vorläufige Selbstbewertung nach Stichprobe gegen die zitierten Kanten und Abschnitte. Spalte „Dorian“ bleibt für die eigene Bewertung leer.
- Thema Kamerasensoren: keine historischen Lieferkanten vorhanden, Frage 4 prüft deshalb die zeitliche Entwicklung der Samsung Sensoren.

| Thema | Nr | Typ | Modus | Kontexte | Tokens ein/aus | Cent | Latenz s | Einschätzung (KI) | Dorian |
|---|---|---|---|---|---|---|---|---|---|
| Batterie | 1 | Direkte Beziehung | rag | 8 | 4396/176 | 0.409 | 3.6 | korrekt: ACC einzige belegte Kante | |
| Batterie | 1 | Direkte Beziehung | graph | 15 | 4709/96 | 0.396 | 1.8 | korrekt: gleiche Aussage, ACC doppelt | |
| Batterie | 2 | Mehrere Stationen | rag | 8 | 4692/140 | 0.415 | 1.8 | korrekt: Kundenliste gedeckt, Insolvenz fehlt | |
| Batterie | 2 | Mehrere Stationen | graph | 31 | 9445/180 | 0.789 | 2.0 | korrekt: unscharf korrekt markiert, Insolvenz fehlt | |
| Batterie | 3 | Keine belegte Beziehung | rag | 8 | 5444/87 | 0.447 | 1.5 | korrekt: Fehlt-Satz, nur Wettbewerber | |
| Batterie | 3 | Keine belegte Beziehung | graph | 30 | 8719/87 | 0.693 | 2.3 | korrekt: Fehlt-Satz, nur Wettbewerber | |
| Batterie | 4 | Historisch gegen aktuell | rag | 8 | 4631/394 | 0.525 | 3.9 | falsch: Fehlt-Satz trotz Beleg A426 | |
| Batterie | 4 | Historisch gegen aktuell | graph | 16 | 6641/354 | 0.657 | 3.3 | teilweise: Historie gedeckt, heute nur Partner | |
| Batterie | 5 | Folgefrage auf den Bestand | rag | 8 | 5497/193 | 0.499 | 2.3 | teilweise: VW, BMW korrekt, ACC fehlt | |
| Batterie | 5 | Folgefrage auf den Bestand | graph | 44 | 12803/454 | 1.212 | 6.6 | teilweise: vollständig, Zeitbezug überdehnt | |
| TSMC | 1 | Direkte Beziehung | rag | 8 | 7059/259 | 0.646 | 2.9 | teilweise: belegt, Altera ohne Zeit, Amazon fehlt | |
| TSMC | 1 | Direkte Beziehung | graph | 38 | 9570/175 | 0.797 | 2.2 | teilweise: Zeit korrekt, Amazon, Sony fehlen | |
| TSMC | 2 | Mehrere Stationen | rag | 8 | 6621/233 | 0.601 | 2.3 | teilweise: Nvidia, Sony korrekt, ARM fehlt | |
| TSMC | 2 | Mehrere Stationen | graph | 39 | 10611/463 | 0.399 | 4.3 | teilweise: ARM, Nvidia, NXP korrekt, Sony fehlt | |
| TSMC | 3 | Keine belegte Beziehung | rag | 8 | 7269/39 | 0.563 | 1.1 | korrekt: Fehlt-Satz, Realtek nur bei UMC | |
| TSMC | 3 | Keine belegte Beziehung | graph | 39 | 10350/38 | 0.258 | 1.1 | korrekt: Fehlt-Satz, Realtek nur bei UMC | |
| TSMC | 4 | Historisch gegen aktuell | rag | 8 | 7105/252 | 0.525 | 2.5 | teilweise: aktuelle Kunden als historisch | |
| TSMC | 4 | Historisch gegen aktuell | graph | 38 | 9318/326 | 0.310 | 2.7 | teilweise: Zeit gedeckt, HiSilicon doppelt | |
| TSMC | 5 | Folgefrage auf den Bestand | rag | 8 | 6547/448 | 0.433 | 3.6 | falsch: Zahl 1,92 Prozent vermischt | |
| TSMC | 5 | Folgefrage auf den Bestand | graph | 38 | 9576/406 | 0.296 | 5.1 | korrekt: Fehlt-Satz gedeckt | |
| Kamerasensoren | 1 | Direkte Beziehung | rag | 8 | 5833/399 | 0.617 | 4.1 | korrekt: sechs Sensoren gedeckt, Leak unmarkiert | |
| Kamerasensoren | 1 | Direkte Beziehung | graph | 20 | 6526/187 | 0.574 | 2.1 | teilweise: Leak als Herstellung, HP2 fehlt | |
| Kamerasensoren | 2 | Mehrere Stationen | rag | 8 | 7452/202 | 0.650 | 2.1 | teilweise: nur Vivo und Samsung, Rest fehlt | |
| Kamerasensoren | 2 | Mehrere Stationen | graph | 23 | 9297/429 | 0.458 | 5.6 | teilweise: Leaks gehedgt, Vivo Sony fehlt | |
| Kamerasensoren | 3 | Keine belegte Beziehung | rag | 8 | 6408/96 | 0.524 | 1.5 | korrekt: Fehlt-Satz, kein Satz verbindet | |
| Kamerasensoren | 3 | Keine belegte Beziehung | graph | 6 | 3797/149 | 0.352 | 1.9 | korrekt: Fehlt-Satz, kein Satz verbindet | |
| Kamerasensoren | 4 | Historisch gegen aktuell | rag | 8 | 7326/235 | 0.534 | 2.9 | teilweise: Leak markiert, HP1 fehlt | |
| Kamerasensoren | 4 | Historisch gegen aktuell | graph | 22 | 8568/518 | 0.409 | 4.1 | teilweise: HP6 aktuell, HP2 historisch fraglich | |
| Kamerasensoren | 5 | Folgefrage auf den Bestand | rag | 8 | 7394/719 | 0.878 | 5.2 | teilweise: Xiaomi SmartSens übersehen | |
| Kamerasensoren | 5 | Folgefrage auf den Bestand | graph | 18 | 9482/329 | 0.892 | 4.4 | teilweise: Samsung-Zitate ohne Deckung, Leak | |

## Zusammenfassung nach Fragetyp (alle drei Themen)

| Typ | Modus | korrekt | teilweise | falsch | Mittel Kontexte | Mittel Tokens ein | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|---|---|
| Direkte Beziehung | rag | 2 | 1 | 0 | 8.0 | 5763 | 0.557 | 3.6 |
| Direkte Beziehung | graph | 1 | 2 | 0 | 24.3 | 6935 | 0.589 | 2.0 |
| Mehrere Stationen | rag | 1 | 2 | 0 | 8.0 | 6255 | 0.555 | 2.1 |
| Mehrere Stationen | graph | 1 | 2 | 0 | 31.0 | 9784 | 0.549 | 4.0 |
| Keine belegte Beziehung | rag | 3 | 0 | 0 | 8.0 | 6374 | 0.511 | 1.4 |
| Keine belegte Beziehung | graph | 3 | 0 | 0 | 25.0 | 7622 | 0.434 | 1.8 |
| Historisch gegen aktuell | rag | 0 | 2 | 1 | 8.0 | 6354 | 0.528 | 3.1 |
| Historisch gegen aktuell | graph | 0 | 3 | 0 | 25.3 | 8176 | 0.459 | 3.4 |
| Folgefrage auf den Bestand | rag | 0 | 2 | 1 | 8.0 | 6479 | 0.604 | 3.7 |
| Folgefrage auf den Bestand | graph | 1 | 2 | 0 | 33.3 | 10620 | 0.800 | 5.3 |

Summe je Modus über 15 Fragen: RAG 6 korrekt, 7 teilweise, 2 falsch, 8.27 Cent. Graph 6 korrekt, 9 teilweise, 0 falsch, 8.49 Cent.


## Leitfrage: Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG, wann ist sie nur Aufwand?

Antwort nur aus diesen 30 Antworten (3 Themen, 5 Fragetypen, 2 Modi):

**Wo der Graph geholfen hat.**
- Fragen mit Zeitbezug (Typ 4): In der Batterie Untersuchung verfehlte RAG die Antwort ganz (Fehlt-Satz, obwohl A426 LG und Panasonic als frühere Tesla Lieferanten nennt), der Graph trennte „früher" und „heute" über die Zeitbezug Kanten K437 und K438. Bei TSMC trennte der Graph Altera und Huawei als historisch sauber, RAG ordnete aktuelle Kunden fälschlich als historisch ein. Bei den Kamerasensoren gab es keine historischen Lieferkanten, dort kein Vorteil.
- Bestandsfragen über mehrere Quellen (Typ 5): Batterie, der Graph fand zusätzlich die ACC Beteiligungen von Stellantis und Mercedes-Benz, die RAG nicht abrief. TSMC, der Graph lieferte den korrekten Fehlt-Satz, RAG vermischte eine Umsatzzahl mit einem Beteiligungsanteil. Bei den Kamerasensoren beide teilweise falsch.
- Unscharfe Belege: Der Graph kann den Status „unscharf belegt" und Leak Vermutungen markieren (Kamera, Frage 2), RAG kennt keinen Status.

**Wo der Graph nur Aufwand war.**
- Einzelfakten (Typ 1) und Fragen ohne Verbindung (Typ 3): Gleiche Qualität, 3 von 3 Fehlt-Sätzen in beiden Modi richtig. Der Graph schickte im Mittel 24 bis 25 statt 8 Kontexte und rund 1200 Eingabetokens mehr.
- „Mehrere Stationen" (Typ 2): Keine einzige Antwort bildete einen Pfad über mehrere Stationen, beide Modi lieferten Listen mit je eigenen Lücken (TSMC: RAG ohne ARM und NXP, Graph ohne Sony). Kein erkennbarer Vorteil.

**Wo der Graph neue Fehler einbrachte.** Fehler in der Extraktion pflanzen sich fort: Leak Vermutungen als belegte Herstellung (Kamera, K362 bis K364), falscher Zeitbezug „aktuell" bei Beteiligungskanten (Batterie, K424, K425, K456), eine umgekehrte Kante (K455) und eine falsche Kante (TSMC besitzt Beteiligung an Apple, K171, vom Modell nicht verwendet). RAG hat dafür eigene Fehler: verfehlte Abschnitte (Batterie Frage 4 und 5), vermischte Zahlen (TSMC Frage 5).

**Zählung der Selbstbewertung.** RAG 6 korrekt, 7 teilweise, 2 falsch. Graph 6 korrekt, 9 teilweise, 0 falsch. Die beiden „falsch" bei RAG sind Abruffehler oder vermischte Zahlen, die der Graph in denselben Fragen vermied. Im Mittel kostete eine Frage RAG 0,551 Cent, Graph 0,566 Cent, also praktisch gleich, obwohl der Graph rund dreimal so viele Kontexte schickt (Kosten und Tokens laufen nicht parallel, Ursache nicht geprüft).

**Vorläufiges Fazit.** Graphgestützte Suche lohnt sich nach diesen Daten bei Fragen, deren Antwort an Kanten Eigenschaften hängt (Zeitbezug, Beteiligung, Status) und die sich über mehrere Abschnitte verteilen. Bei Einzelfakten und bei der Frage nach einer nicht vorhandenen Beziehung bringt sie keinen messbaren Gewinn. Sie ist nur so gut wie die Kanten: Wo die Extraktion Leaks, Richtungen oder Zeitbezug falsch setzt, übernimmt die Antwort den Fehler.

**Grenzen.**
- Sehr kleine Stichprobe: 15 Fragen je Modus, drei Fragen je Typ, jeder Typ nur dreimal.
- Ein Lauf je Frage, keine Wiederholung. Die Modelle sind nicht deterministisch, Unterschiede von einer Antwort können Zufall sein.
- Selbstbewertung durch die KI, nur stichprobenartig gegen die zitierten Kanten und Abschnitte geprüft. Vollständigkeit wurde nur gegen die Kanten und die geholten Abschnitte beurteilt, nicht gegen die Welt. Dorians Bewertung steht aus.
- Die Fragen wurden von derselben KI passend zu den Daten formuliert, das begünstigt Fragen, die in den Daten beantwortbar sind.
- Die Themen unterscheiden sich stark in der Datenlage (Kamera ohne Apple und Google Kanten, Batterie mit Rauschkanten), das Ergebnis hängt von den Daten mindestens so stark ab wie vom Modus.
- Kosten sind die gespeicherten Kosten je Frage, die Streuung ist nicht erklärt.

## Nachtrag 05.10.: Pfadsuche

Neue Auswertung `docs/eval_v2.md` (Untersuchung 28, Batterie, erweitert, 112 Kanten; Antwort-Prompt A-V4 mit Pfadblock; 6 Fragen je Modus, je ein Fragetyp; 8,3 Cent). Skript und Fragen: `scripts/eval.py` (gibt jetzt Anzahl und Kette der Pfade aus), `scripts/questions_batterie_v2.json`.

Kernergebnis, ehrlich getrennt:
- **Was sich geändert hat:** Bei der Frage „Wie hängen BMW und Volkswagen zusammen?“ sagt RAG „keine direkte Beziehung“, der Graph nennt zwei belegte Umwege (BMW ← CATL → Volkswagen, BMW ← Samsung SDI → Volkswagen). Das war im Stand ohne Pfade (oben, „Mehrere Stationen“: keine einzige Antwort mit Pfad) nicht möglich. Bei der Bestandsfrage zu Beteiligungen fand der Graph mehr gedeckte Kanten (ProLogium, Xpeng), RAG dafür das Stellantis-CATL-Gemeinschaftsunternehmen, das dem Graph fehlte.
- **Was gleich geblieben ist:** Einzelfakten und der Fehlt-Fall (Tesla und GM) sind in beiden Modi gleich gut, der Graph kostet dort rund das 1,3- bis 1,6-Fache bei dreifachem Kontext. Mittelwerte V2: RAG 0,54 Cent, Graph 0,85 Cent.
- **Was nicht besser wurde:** „Früher gegen heute“ (Tesla) beide Modi mit Fehlern in der Zeitzuordnung, weil in dieser Untersuchung keine `historisch`-Kante zu Tesla existiert. Pfade, die nicht zur Frage passen (Beteiligung an einem Lade-Gemeinschaftsunternehmen, 6 Pfade bei Frage 6), kosten Kontext und müssen vom Modell ignoriert werden.
- **Grenze:** Ein Pfad existiert nur, wenn die Extraktion alle Kanten fand. Tesla und GM sind im Text über CATL verbunden (A570), in der Karte nicht. Tesla und EVE Energy: RAG fand den direkten Vertrag, der Graph nicht (`docs/prompts.md`, A-V4).
- Selbstbewertung der KI, 6 Fragen je Modus: RAG 3 korrekt, 2 teilweise, 1 falsch. Graph 4 korrekt, 2 teilweise, 0 falsch. Das stützt die frühere Aussage („Graph hilft bei Beziehungen über mehrere Einträge“) und ergänzt sie um Pfade, bleibt aber ein Hinweis und kein Beweis.


## Nachtrag: finale Auswertung V3

Neue Auswertung `docs/eval_v3.md` auf der finalen Demo-Untersuchung 35 (Batterie, 15 Quellen, erweitert um Stellantis und Hyundai: 92 Kanten, 128 Entitäten; Antwort-Prompt A-V4.2; 6 Fragen je Modus; 7,9 Cent). Fragen: `scripts/questions_final.json`.

- Selbstbewertung der KI, Stichprobe gegen die Belege: RAG 2 korrekt, 3 teilweise, 1 falsch. Graph 3 korrekt, 2 teilweise, 1 falsch (V2: RAG 3/2/1, Graph 4/2/0).
- Klarer Vorteil des Graphen beim gemeinsamen Zulieferer (BMW und Tesla über CATL): RAG verneinte und zitierte einen Beleg, der den Satz nicht enthält. Fehlt-Fall und Einzelfakt sind gleich gut, Graph 1,6 Mal teurer (0,81 gegen 0,51 Cent im Mittel).
- Schwächen des Graphen: falscher Zeitbezug bei „früher gegen heute“ (Tesla), vertauschte Richtung bei einer Beteiligung (Valencia). Pfad Tesla zu Volkswagen formal belegt, inhaltlich dünn (über „LFP cells“).
- Offen: Zusammenführung fand keine Dubletten (Daimler und Mercedes-Benz, PowerCo-Varianten bleiben getrennt). Ein Lauf, Selbstbewertung, Dorians Bewertung steht aus.
