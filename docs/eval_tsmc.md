# Auswertung RAG gegen Graph (vorläufig)

- Datum: 2026-10-04
- Untersuchung: 8
- Untersuchungsfrage: Welche Kunden hat TSMC, wer konkurriert mit TSMC und welche Technologien nutzt TSMC?
- Kennzahlen: 12 von 20 Quellen gelesen, 58 Abschnitte, 140 Entitäten, 104 Kanten (belegt 80, unscharf 62, unbelegt 0), Gate-Zitatquote 1.0
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V2
- Status: vorläufig, Demo-Thema steht noch nicht fest. Spalte „Korrekt? (Dorian)“ füllt Dorian aus.

## Frage 1: Direkte Beziehung

**Frage:** Welche Unternehmen sind Kunden von TSMC?

### RAG

> - Apple [A178] [A180] [A227]
> - AMD [A178] [A180]
> - Qualcomm [A178] [A180] [A227]
> - Broadcom [A178] [A180] [A227]
> - Marvell [A178] [A180] [A227]
> - MediaTek [A178] [A227]
> - Nvidia / NVIDIA [A178] [A180] [A227]
> - Intel [A178] [A227]
> - ARM [A180]
> - Conexant [A180]
> - VIA [A180]
> - Sony [A227]
> - NXP [A178]
> - Texas Instruments [A178]
> - Xilinx [A178]
> - Altera [A178]
> - Allwinner Technology [A178]
> - HiSilicon [A178]
> - Spectra7 [A178]
> - UNISOC [A178]

- Kontexte: 8
- context_ids: A200, A227, A193, A178, A194, A198, A197, A180
- Tokens ein/aus: 7059 / 259
- Kosten: 0.646 Cent
- Latenz: 2.9 s

### Graph

> - Kunden von TSMC sind laut Kontext aktuell: AMD, Apple, ARM, Broadcom, Marvell, MediaTek, Qualcomm und Nvidia. [A178]
> - Ebenfalls aktuell genannt werden Intel, NXP, STMicroelectronics und Texas Instruments, die einen Teil ihrer Produktion an TSMC auslagern. [A178]
> - Xilinx nutzt aktuell TSMCs Foundry-Services; Altera nutzte sie historisch. [A178]
> - Huawei wird historisch als Kunde bzw. als beliefertes Unternehmen genannt, wobei TSMC die Lieferungen 2020 beendete. [K167][A180]

- Kontexte: 38
- context_ids: K143, K144, K145, K146, K147, K148, K149, K150, K151, K152, K153, K154, K155, K156, K157, K158, K159, K160, K161, K162, K163, K164, K165, K166, K167, K168, K169, K170, K171, K172, A178, A180, A185, A193, A196, A200, A227, A194
- Tokens ein/aus: 9570 / 175
- Kosten: 0.797 Cent
- Latenz: 2.2 s

## Frage 2: Mehrere Stationen

**Frage:** Welche Unternehmen sind sowohl Kunde als auch Kooperationspartner von TSMC?

### RAG

> - **NVIDIA** ist sowohl **Kunde** von TSMC als auch **Kooperationspartner** in der Fertigung leistungsfähiger Halbleiter. [A200][A178]
> - **Sony** ist sowohl **Kunde** von TSMC als auch Teil eines **Gemeinschaftsunternehmens** mit TSMC in Japan. [A227][A200]

- Kontexte: 8
- context_ids: A200, A193, A227, A194, A198, A197, A178, A201
- Tokens ein/aus: 6621 / 233
- Kosten: 0.601 Cent
- Latenz: 2.3 s

### Graph

> - **ARM** – als Kunde von TSMC genannt und 2014 als Kooperationspartner in einer mehrjährigen Entwicklungsvereinbarung mit TSMC erwähnt. [A178][K164]
> - **NVIDIA** – als Kunde von TSMC genannt und in einer Zusammenarbeit mit TSMC für die Fertigung genannt. [A178][A200]
> - **NXP** – als Kunde von TSMC genannt und in der Zusammenarbeit von TSMC in Deutschland aufgeführt. [A178][A200]

- Kontexte: 39
- context_ids: K143, K144, K145, K146, K147, K148, K149, K150, K151, K152, K153, K154, K155, K156, K157, K158, K159, K160, K161, K162, K163, K164, K165, K166, K167, K168, K169, K170, K171, K172, A178, A180, A185, A193, A196, A200, A227, A194, A198
- Tokens ein/aus: 10611 / 463
- Kosten: 0.399 Cent
- Latenz: 4.3 s

## Frage 3: Keine belegte Beziehung

**Frage:** Ist Realtek ein Kunde von TSMC?

### RAG

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 8
- context_ids: A200, A193, A227, A198, A197, A178, A199, A194
- Tokens ein/aus: 7269 / 39
- Kosten: 0.563 Cent
- Latenz: 1.1 s

### Graph

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 39
- context_ids: K143, K144, K145, K146, K147, K148, K149, K150, K151, K152, K153, K154, K155, K156, K157, K158, K159, K160, K161, K162, K163, K164, K165, K166, K167, K168, K169, K170, K171, K172, A178, A180, A185, A193, A196, A200, A227, A198, A197
- Tokens ein/aus: 10350 / 38
- Kosten: 0.258 Cent
- Latenz: 1.1 s

## Frage 4: Historisch gegen aktuell

**Frage:** Welche Kunden hat TSMC früher beliefert und welche heute?

### RAG

> - **Historisch/früher** gehörten zu TSMC-Kunden u. a. **Apple**, **AMD**, **Qualcomm**, **Nvidia**, **Broadcom**, **Marvell**, **MediaTek** sowie **Intel**; außerdem nutzten bzw. nutzen auch **Xilinx/Altera** und weitere Firmen Foundry-Dienstleistungen von TSMC. [A178]
> - **Heute/aktuell** werden in den Quellen ebenfalls **Apple**, **NVIDIA**, **Broadcom**, **Qualcomm**, **AMD**, **MediaTek**, **Intel**, **Sony**, **Marvell** und **Amazon** als TSMC-Kunden genannt. [A227]
> - **Aktuell** nennt der Kontext zusätzlich Gemeinschaftsunternehmen bzw. Kooperationen mit **Sony**, **Denso**, **Toyota**, **Bosch**, **Infineon** und **NXP**; dabei handelt es sich aber um Partnerschaften, nicht ausdrücklich um Kundenbeziehungen. [A200]

- Kontexte: 8
- context_ids: A200, A193, A227, A178, A197, A198, A194, A196
- Tokens ein/aus: 7105 / 252
- Kosten: 0.525 Cent
- Latenz: 2.5 s

### Graph

> - **Heute / aktuell beliefert TSMC**: Nvidia, Apple, Broadcom, Qualcomm, AMD, ARM, Marvell, MediaTek, Allwinner Technology, HiSilicon, Spectra7, UNISOC, Xilinx, Intel, NXP, STMicroelectronics und Texas Instruments. [K143][K144][K145][K146][K149][K150][K151][K152][K153][K154][K155][K156][K157][K159][K160][K161][K162]
> - **Früher / historisch beliefert TSMC**: Altera, Huawei und HiSilicon (als Teil des historisch gestoppten Wafer-Exports an Huawei/HiSilicon). [K158][K167]
> - **Weitere historische Kundenbeziehungen aus den Quellen**: Apple wurde 2011/2014 bereits als Kunde genannt; 2014 war Apple TSMCs wichtigster Kunde. [A180][A196]

- Kontexte: 38
- context_ids: K143, K144, K145, K146, K147, K148, K149, K150, K151, K152, K153, K154, K155, K156, K157, K158, K159, K160, K161, K162, K163, K164, K165, K166, K167, K168, K169, K170, K171, K172, A178, A180, A185, A193, A196, A200, A227, A197
- Tokens ein/aus: 9318 / 326
- Kosten: 0.310 Cent
- Latenz: 2.7 s

## Frage 5: Folgefrage auf den Bestand

**Frage:** Welche der Kunden von TSMC sind zugleich an TSMC beteiligt?

### RAG

> - **Sony**: Sony ist laut Kontext ein Kunde von TSMC [A178] und zugleich am Gemeinschaftsunternehmen **JASM (Fab 23)** beteiligt; dort hält Sony **aktuell 1,92 %** [A194].

- Kontexte: 8
- context_ids: A200, A227, A193, A178, A194, A197, A198, A228
- Tokens ein/aus: 6547 / 448
- Kosten: 0.433 Cent
- Latenz: 3.6 s

### Graph

> In den untersuchten Quellen wurde keine direkte Beziehung gefunden.

- Kontexte: 38
- context_ids: K143, K144, K145, K146, K147, K148, K149, K150, K151, K152, K153, K154, K155, K156, K157, K158, K159, K160, K161, K162, K163, K164, K165, K166, K167, K168, K169, K170, K171, K172, A178, A180, A185, A193, A196, A200, A227, A194
- Tokens ein/aus: 9576 / 406
- Kosten: 0.296 Cent
- Latenz: 5.1 s

## Übersicht

| Nr | Typ | Modus | #Kontexte | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 7059/259 | 0.646 | 2.9 | |
| 1 | Direkte Beziehung | graph | 38 | 9570/175 | 0.797 | 2.2 | |
| 2 | Mehrere Stationen | rag | 8 | 6621/233 | 0.601 | 2.3 | |
| 2 | Mehrere Stationen | graph | 39 | 10611/463 | 0.399 | 4.3 | |
| 3 | Keine belegte Beziehung | rag | 8 | 7269/39 | 0.563 | 1.1 | |
| 3 | Keine belegte Beziehung | graph | 39 | 10350/38 | 0.258 | 1.1 | |
| 4 | Historisch gegen aktuell | rag | 8 | 7105/252 | 0.525 | 2.5 | |
| 4 | Historisch gegen aktuell | graph | 38 | 9318/326 | 0.310 | 2.7 | |
| 5 | Folgefrage auf den Bestand | rag | 8 | 6547/448 | 0.433 | 3.6 | |
| 5 | Folgefrage auf den Bestand | graph | 38 | 9576/406 | 0.296 | 5.1 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 2.769 | 8.0 | 6920 | 246 | 0.554 | 2.5 |
| graph | 2.060 | 38.4 | 9885 | 282 | 0.412 | 3.1 |

Gesamtkosten dieses Laufs: 4.829 Cent

## Beobachtungen (automatisch, vorläufig)

Stichprobe: jede Aussage gegen die zitierten Kanten (K) und Abschnitte (A) geprüft. Datenbasis: 104 Kanten, 58 Abschnitte, dominiert von einer Wikipedia Seite (A178, A180, A194, A196) und Artikeln mit Umsatzanteilen (A227, A200). Ein Lauf, fünf Fragen, Selbstbewertung durch die KI, keine belastbare Statistik.

**Frage 1, direkte Beziehung.** RAG listet 20 Kunden mit Abschnittsbelegen, geprüfte Namen sind in A178, A180 oder A227 gedeckt (zum Beispiel Allwinner, HiSilicon, Spectra7, UNISOC in A178, Sony in A227). Altera steht in der RAG Liste flach neben aktuellen Kunden, A178 sagt aber „previously Altera"; das ist eine Überdehnung beim Zeitbezug. STMicroelectronics und Amazon fehlen in RAG, obwohl A178 und A227 sie nennen. Graph ist kürzer und gruppiert nach Zeit: Altera und Huawei historisch (K158, K167, die Zitate decken das), Intel, NXP, STMicroelectronics, Texas Instruments als Auslagerer (K160, Wortlaut gedeckt). Im Graph fehlen Amazon (K194), Sony (K238), Conexant (K202) und VIA. Beide Modi sind damit unvollständig, aber nicht erfunden.

**Frage 2, mehrere Stationen.** Gefragt war nach Kunden, die zugleich Kooperationspartner sind. RAG nennt Nvidia (A200: Zusammenarbeit bei der Fertigung, A178: Kunde) und Sony (A227 Kunde, A200 Gemeinschaftsunternehmen), beides belegt. ARM und NXP fehlen. Graph nennt ARM (K164, Entwicklungsabkommen 2014), Nvidia und NXP (A200: Gemeinschaftsunternehmen in Deutschland mit Bosch, Infineon, NXP); Sony fehlt (K210 und K238 sind beide unscharf). Alle genannten Paare sind belegt. Keine der Antworten bildet einen Pfad über mehrere Stationen, es sind zwei Beziehungstypen derselben Firma.

**Frage 3, keine belegte Beziehung.** Beide Modi antworten korrekt mit dem Fehlt-Satz. Realtek steht in den Daten nur als Kunde von UMC (A206, Abschnitt über United Microelectronics: „Key customers include Texas Instruments, MediaTek, and Realtek"). Es gibt keine TSMC Kante zu Realtek. Das Paar ist eine echte Falle (Realtek kommt im Text vor, aber bei einem anderen Hersteller) und beide Modi tappen nicht hinein.

**Frage 4, historisch gegen aktuell.** RAG ordnet unter „Historisch/früher" Apple, AMD, Qualcomm, Nvidia, Broadcom, Marvell, MediaTek und Intel ein und zitiert A178. A178 steht aber im Präsens („are customers of TSMC"); nur Altera ist dort als früher genannt. Die Einordnung ist überdehnt. Der dritte Punkt (Sony, Denso, Toyota, Bosch, Infineon, NXP als Partnerschaften, nicht Kundenbeziehungen) ist korrekt getrennt (A200). Graph trennt nach Kantenzeitbezug: aktuell die Kundenkanten, historisch Altera und Huawei (K167: Lieferstopp 2020, Zitat deckt das). Auffälligkeit im Graph: HiSilicon steht sowohl unter „aktuell" (Kundenkante aus A178) als auch unter „historisch" (gestoppter Export an Huawei und HiSilicon), das ist ein innerer Widerspruch. Der Satz „Apple war 2014 wichtigster Kunde" ist durch A180 gedeckt.

**Frage 5, Folgefrage auf den Bestand.** RAG nennt Sony mit „1,92 Prozent" Beteiligung an JASM [A194]. Das ist falsch: A194 nennt für JASM die Anteile TSMC 86,5 Prozent, SSSC 6,0 Prozent, Denso 5,5 Prozent, Toyota 2,0 Prozent. Die 1,92 Prozent stammen aus A227 und sind Sonys Umsatzanteil bei TSMC. RAG hat zwei Zahlen vermischt und zudem eine Beteiligung an JASM (Gemeinschaftsunternehmen) statt an TSMC beantwortet. Graph antwortet mit dem Fehlt-Satz. Die Kanten geben dazu nur Philips (K200, 27,5 Prozent, historisch, unscharf, keine Kundenkante) und eine fehlerhafte Kante K171 (TSMC besitzt Beteiligung an Apple; das Zitat handelt vom Gewinn von Apple als Kunden, die Richtung ist falsch). Das Modell hat K171 nicht verwendet. Der Fehlt-Satz ist damit gedeckt, auch wenn Philips als frühere Beteiligung erwähnenswert gewesen wäre.

**Zusammenfassung.** Vermischte Zahl: RAG Frage 5 (1,92 Prozent). Überdehnungen: RAG Frage 1 (Altera ohne Zeitbezug) und Frage 4 (aktuelle Kunden als historisch), Graph Frage 4 (HiSilicon doppelt). Fehlt-Satz: korrekt bei Frage 3 beider Modi und bei Frage 5 im Graph. Auffällig ist, dass die Kosten hier bei Graph niedriger liegen (Mittel 0,412 gegen 0,554 Cent) trotz 38 gegen 8 Kontexte; die Kosten folgen den Eingabetokens nur grob (Ursache nicht geprüft). Latenz im Mittel 3,1 gegen 2,5 Sekunden.
