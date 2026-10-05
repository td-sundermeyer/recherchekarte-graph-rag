# Auswertung V2: RAG gegen Graph mit Pfadsuche (Untersuchung 28, Batterie)

- Datum: 2026-10-05
- Untersuchung: 28
- Untersuchungsfrage: Welche Batteriezellenhersteller beliefern Volkswagen, BMW, Mercedes-Benz und Tesla, und an welchen Zellherstellern sind die Autohersteller beteiligt?
- Kennzahlen: 23 Quellen gelesen (15 angefragt, dazu die Erweiterung, der Zähler im Skript nimmt nur die ursprüngliche Anfrage), 59 Abschnitte, 148 Entitäten, 112 Kanten (belegt 110, unscharf 35, unbelegt 3), Gate-Zitatquote 0.98
- Modelle: Extraktion gpt-5.4-nano, Eskalation gpt-5.4-mini, Antwort gpt-5.4-mini, Embedding text-embedding-3-small
- Antwort-Prompt-Version: V4
- Status: Auswertung vom 05.10.2026 mit Antwort-Prompt A-V4 (Pfade), ein Lauf je Frage und Modus. Fragen in `scripts/questions_batterie_v2.json`, erzeugt mit `python -m scripts.eval 28 --questions scripts/questions_batterie_v2.json --out docs/eval_v2.md`. Einschätzungen unten sind eine Selbstbewertung der KI nach Stichprobe gegen die Kanten und Abschnitte der Datenbank, Spalte „Dorian“ bleibt für die eigene Bewertung. Frage 4 nennt „GM“ statt „General Motors“, damit der Namensabgleich den Knoten sicher findet.

## Frage 1: Direkte Beziehung

**Frage:** Welche Zellhersteller liefern an BMW?

### RAG

> **Kurzantwort:** BMW wird im Kontext von **CATL**, **SVOLT** und **EVE Energy** als Zelllieferant genannt; zusätzlich wird **Samsung SDI** über frühere Verträge am Göd-Standort mit BMW in Verbindung gebracht.
>
> **Belege:**
> - BMWs größter Zellpartner seit 2018 ist **CATL**; BMW verlässt sich zudem stark auf **SVOLT, CATL und EVE Energy** für die Batterieversorgung [A569]
> - Für BMWs neue Modelle sind die sechsten Zellen von BMW definiert, und **CATL, EVE Energy und weitere Hersteller** übernehmen die Versorgung [A551]
> - Im Kontext heißt es auch, dass der Samsung-SDI-Standort in Ungarn zuvor Verträge für **BMW** bedient hat [A584]
> - Der Göd-Komplex von Samsung SDI wird als Standort beschrieben, der 46-mm-Zellen für **BMW** herstellt [A585]
>
> **Nicht belegt:** Ob BMW darüber hinaus noch weitere Zellhersteller bezieht, geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 8
- context_ids: A569, A584, A586, A555, A551, A585, A568, A556
- Pfade: 0
- Tokens ein/aus: 5365 / 384
- Kosten: 0.575 Cent
- Latenz: 3.7 s

### Graph

> **Kurzantwort:** An BMW liefern in den Quellen CATL, EVE Energy und SVOLT; Samsung SDI wird ebenfalls als Lieferant genannt, teils unscharf belegt. BMW kooperiert zudem mit CATL, das ist aber keine Lieferbeziehung.
>
> **Belege:**
> - CATL liefert an BMW; BMWs neue Sechste-Generation-Zellen werden von BMW definiert, CATL übernimmt die Versorgung [K674], [A551]
> - EVE Energy liefert an BMW [K675], [A551]
> - SVOLT liefert an BMW; BMW verlässt sich laut Quelle auf SVOLT, CATL und EVE Energy für die Batterieversorgung [K711], [A569]
> - Samsung SDI liefert an BMW, allerdings nur **unscharf belegt** über frühere Verträge des Göd-Werks mit BMW [K722], [K723], [A584]
> - BMW und CATL kooperieren bei der Entwicklung des EU Battery Passport; das belegt eine Zusammenarbeit, nicht Lieferung [K712], [A569]

- Kontexte: 29
- context_ids: K674, K675, K698, K711, K712, K722, K666, K676, K697, K699, K700, K704, K706, K715, K721, K723, K727, K728, K729, K730, A551, A566, A569, A584, A549, A568, A587, A586, A555
- Pfade: 0
- Tokens ein/aus: 8592 / 251
- Kosten: 0.757 Cent
- Latenz: 2.3 s

## Frage 2: Gemeinsamer Zulieferer

**Frage:** Welche Zellhersteller beliefern sowohl BMW als auch Mercedes-Benz?

### RAG

> **Kurzantwort:** CATL und Samsung SDI beliefern beide BMW und Mercedes-Benz. CATL ist in den Quellen sowohl für BMW als auch für Mercedes-Benz als Zelllieferant genannt; Samsung SDI wird ebenfalls in Zusammenhang mit Lieferungen an beide Hersteller erwähnt.
>
> **Belege:**
> - BMW bezieht Zellversorgung u. a. von CATL [A569]
> - Mercedes-Benz erhält ebenfalls Batteriezellen von CATL, etwa aus dem Werk in Ungarn [A569]
> - BMW wird in den Quellen auch als Kunde von Samsung SDI genannt [A584]
> - Für Mercedes-Benz werden in den untersuchten Quellen ebenfalls frühere bzw. bestehende Lieferbeziehungen von Samsung SDI erwähnt [A584]

- Kontexte: 8
- context_ids: A569, A556, A586, A557, A547, A584, A548, A555
- Pfade: 0
- Tokens ein/aus: 4684 / 386
- Kosten: 0.525 Cent
- Latenz: 3.5 s

### Graph

> **Kurzantwort:** CATL beliefert sowohl BMW als auch Mercedes-Benz. Samsung SDI wird in den Quellen ebenfalls im Zusammenhang mit beiden genannt, aber nur **unklar belegt**.
>
> **Belege:**
> - CATL liefert an BMW; BMWs neue Modelle werden laut Quelle unter anderem von CATL mit Zellen versorgt [K674].
> - CATL liefert an Mercedes-Benz; Mercedes bekommt laut Quelle Batteriezellen aus CATLs Werk in Ungarn [K715].
> - Damit ist CATL der klar belegt gemeinsame Zellhersteller für beide Marken [K674][K715].
> - Samsung SDI wird in den untersuchten Quellen als bisheriger Lieferant für BMW und „most recently Mercedes-Benz“ erwähnt, aber nur **belegt, unklar** [K722][K723].
>
> **Nicht belegt:** Ob Samsung SDI aktuell und eindeutig beide beliefert, geht aus den Quellen nicht klar hervor.

- Kontexte: 29
- context_ids: K674, K715, K698, K699, K661, K662, K663, K665, K675, K711, K712, K713, K714, K716, K722, K723, K734, K737, K664, K666, A551, A569, A566, A547, A557, A584, A556, A549, A586
- Pfade: 2
- Tokens ein/aus: 8416 / 414
- Kosten: 0.818 Cent
- Latenz: 3.4 s
  - Pfad 1: BMW ←liefert an— CATL —liefert an→ Mercedes-Benz [K674, K715]
  - Pfad 2: BMW —besitzt beteiligung→ IONCHI ←besitzt beteiligung— Mercedes-Benz [K698, K699]

## Frage 3: Indirekte Verbindung ohne direkte Kante

**Frage:** Wie hängen BMW und Volkswagen zusammen?

### RAG

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen BMW und Volkswagen gefunden.
>
> **Belege:**
> - Die Quellen beschreiben BMWs Batteriebeziehungen mit CATL, SVOLT und EVE Energy sowie eine gemeinsame Entwicklung des EU Battery Passport mit CATL, nicht mit Volkswagen [A569].
> - Volkswagen wird separat mit Gotion und PowerCo im Zusammenhang mit der Unified Cell sowie mit Samsung SDI erwähnt, nicht mit BMW [A569][A586][A623].
> - Beide Hersteller erscheinen in denselben Quellen als getrennte Autohersteller mit jeweils eigenen Batteriepartnern und Lieferketten [A569][A584][A585].
> - Es wird keine Kooperation, Beteiligung oder Lieferbeziehung zwischen BMW und Volkswagen selbst genannt [A569][A584][A623].

- Kontexte: 8
- context_ids: A569, A586, A577, A584, A623, A568, A585, A548
- Pfade: 0
- Tokens ein/aus: 4743 / 247
- Kosten: 0.467 Cent
- Latenz: 2.6 s

### Graph

> **Kurzantwort:** Verstanden als indirekte Verbindung: BMW und Volkswagen sind über gemeinsame Batterielieferanten verbunden, nämlich CATL und Samsung SDI, die beide an BMW und an Volkswagen liefern. Eine direkte Eigentums- oder Kooperationsbeziehung zwischen BMW und Volkswagen wird im Kontext nicht belegt.
>
> **Belege:**
> - CATL liefert an BMW und liefert an Volkswagen; damit sind beide Unternehmen über CATL verbunden [K674][K676].
> - Samsung SDI liefert an BMW und liefert an Volkswagen; damit besteht eine zweite indirekte Verbindung über denselben Lieferanten [K722][K727].
> - BMWs neue Generation von Zellen wird laut Kontext von CATL, EVE Energy und anderen Herstellern beliefert; Volkswagen wird ebenfalls als Kunde bzw. strategischer Abnehmer von CATL genannt [A551].
> - Samsung SDI hat zuvor BMW beliefert und liefert nun für Volkswagens Unified-Cell-Programm in Europa [A584][K727].
>
> **Nicht belegt:** Eine direkte Geschäftsbeziehung zwischen BMW und Volkswagen selbst geht aus den untersuchten Quellen nicht hervor.

- Kontexte: 30
- context_ids: K674, K676, K722, K727, K675, K698, K707, K709, K711, K712, K724, K728, K731, K750, K833, K666, K680, K697, K699, K700, A551, A584, A587, A566, A568, A569, A586, A624, A577, A623
- Pfade: 2
- Tokens ein/aus: 8762 / 315
- Kosten: 0.799 Cent
- Latenz: 3.0 s
  - Pfad 1: BMW ←liefert an— CATL —liefert an→ Volkswagen [K674, K676]
  - Pfad 2: BMW ←liefert an— Samsung SDI —liefert an→ Volkswagen [K722, K727]

## Frage 4: Paar ohne Verbindung in den Quellen

**Frage:** Gibt es eine Verbindung zwischen Tesla und GM?

### RAG

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen Tesla und GM gefunden.
>
> **Belege:**
> - Tesla wird als Kunde von LG Energy Solution genannt; LG soll ab 2027 LFP-Zellen für Teslas Megapack 3 liefern [A576].
> - GM war ursprünglich über ein Joint Venture an dem Lansing-Standort beteiligt, verkaufte seinen Anteil aber im Dezember 2024 [A576].
> - Der Text stellt Tesla und GM nur als unterschiedliche Käufer desselben Standorts dar, nicht als Partner oder Lieferbeziehung untereinander [A576].
> - Auch in den weiteren Quellen werden Tesla und GM separat erwähnt, etwa im Zusammenhang mit chinesischen Batteriepartnern bzw. Importen [A568][A570].
>
> **Nicht belegt:** Ob Tesla und GM außerhalb dieser Batterie- und Standortkontexte miteinander kooperieren, steht in den untersuchten Quellen nicht.

- Kontexte: 8
- context_ids: A568, A571, A569, A576, A559, A570, A546, A579
- Pfade: 0
- Tokens ein/aus: 5357 / 273
- Kosten: 0.525 Cent
- Latenz: 3.0 s

### Graph

> **Kurzantwort:** In den untersuchten Quellen wurde keine direkte Beziehung zwischen Tesla und GM gefunden.
>
> **Belege:**
> - Zu Tesla werden Beziehungen zu LG Energy Solution, Panasonic, CATL, BYD, Sunwoda, JUNI und der Produktion in Grünheide beschrieben, aber nicht zu GM [K659][K660][K704][K705][K741][K733][K686].
> - GM wird in den Quellen als früherer Ankerkunde und Equity-Partner von Ultium Cells erwähnt [K718][K719].
> - Die genannten GM-Bezüge betreffen das Lansing-Werk und dessen frühere Joint-Venture-Struktur, nicht Tesla [A576][A579].
> - Eine direkte Tesla-GM-Kante ist in den Kanten und Abschnitten nicht enthalten.
>
> **Nicht belegt:** Ob Tesla und GM historisch oder geschäftlich außerhalb dieser Quellen direkt verbunden sind, geht aus dem Kontext nicht hervor.

- Kontexte: 31
- context_ids: K659, K660, K685, K686, K693, K695, K696, K704, K705, K718, K719, K733, K739, K741, K744, K656, K657, K658, K666, K667, A545, A558, A560, A563, A564, A568, A576, A579, A571, A569, A559
- Pfade: 0
- Tokens ein/aus: 9391 / 291
- Kosten: 0.835 Cent
- Latenz: 2.8 s

## Frage 5: Historisch gegen aktuell

**Frage:** Welche Zellhersteller haben Tesla früher beliefert und welche liefern heute?

### RAG

> **Kurzantwort:** Früher belieferten Tesla vor allem **CATL** und **BYD**; heute liefern bzw. wurden als Lieferanten genannt **CATL, BYD, Sunwoda** und per Vertrag **EVE Energy** für 2026 bis 2030. **Sunwoda** wird in den Quellen als neu hinzugekommener Lieferant beschrieben.  
>
> **Belege:**
> - Tesla hat eine „long-running relationship“ mit **CATL**; das ist der ältere/langjährige Bezug in den Quellen [A568].
> - Tesla bezieht **LFP-Zellen von BYD**; das ist ebenfalls als bestehende Lieferbeziehung genannt [A568].
> - **Sunwoda** wurde „recently added“ und liefert bereits Zellen an Teslas Shanghai Gigafactory [A568].
> - Mit **EVE Energy** schloss Tesla im September einen Vertrag über Energiespeicherzellen für 2026 bis 2030 [A568].
> - Dass Tesla damit nun fünf globale Power-Battery-Lieferanten hat, wird im Kontext zusätzlich erwähnt [A568].

- Kontexte: 8
- context_ids: A568, A569, A546, A545, A586, A555, A563, A554
- Pfade: 0
- Tokens ein/aus: 5469 / 380
- Kosten: 0.581 Cent
- Latenz: 2.8 s

### Graph

> **Kurzantwort:** Früher werden im Kontext vor allem **Panasonic** und **LG Energy Solution** als Zulieferer genannt, auf die Tesla beim 4680-Programm zurückgriff. Heute liefern laut den Quellen **CATL, BYD, Sunwoda** sowie **LG Energy Solution** an Tesla.
>
> **Belege:**
> - Tesla hat sich im 4680-Programm auf Lieferanten wie **LG Energy Solution** und **Panasonic** gestützt [K659][K660].
> - **CATL** liefert an Tesla; von einer „long-running relationship“ ist die Rede [K704].
> - **BYD** liefert an Tesla, darunter rund 20 % der Zellen für Teslas Shanghai Megafactory [K705].
> - **Sunwoda** hat begonnen, Zellen an Teslas Shanghai Gigafactory zu schicken [K741].
> - **LG Energy Solution** macht Zellen für Teslas **Megapack 3**; das ist als aktuelle Lieferung beschrieben [K744][A576].
>
> **Nicht belegt:** Ob diese Liste vollständig ist und welche Lieferanten exakt nur „früher“ und welche ausschließlich „heute“ liefern, sagen die Quellen nicht.

- Kontexte: 31
- context_ids: K659, K660, K685, K686, K693, K695, K696, K704, K705, K733, K739, K741, K744, K656, K657, K658, K666, K667, K674, K676, A545, A558, A560, A563, A564, A568, A565, A576, A569, A546, A586
- Pfade: 0
- Tokens ein/aus: 9472 / 564
- Kosten: 0.964 Cent
- Latenz: 4.4 s

## Frage 6: Bestandsfrage über mehrere Quellen

**Frage:** Welche Beteiligungen halten Autohersteller an Zellherstellern?

### RAG

> **Kurzantwort:** In den Quellen werden vor allem zwei Beteiligungen genannt: Volkswagen hält mehr als 26 Prozent an Gotion High-Tech, und Mercedes hat eine Equity-Beteiligung an Farasis Energy. Außerdem gibt es bei Stellantis eine 50:50-JV mit CATL, was aber keine klassische Beteiligung an einem Zellhersteller im Sinne einer Minderheitsbeteiligung ist.  
>
> **Belege:**
> - Volkswagen hat seine Beteiligung an Gotion High-Tech auf mehr als 26 Prozent ausgebaut. [A568]
> - Gotion wird zudem als chinesischer Batteriehersteller beschrieben, an dem Volkswagen eine Equity-Stake hält. [A586]
> - Mercedes hat eine Beteiligung an Farasis Energy erworben; Farasis liefert Batterien für Mercedes-Modelle. [A569]
> - Stellantis hat mit CATL ein 50-50-Joint-Venture zum Bau einer LFP-Gigafactory in Spanien gebildet. [A568]
>
> **Nicht belegt:** Weitere Beteiligungen von Autoherstellern an Zellherstellern werden in den untersuchten Quellen nicht genannt.

- Kontexte: 8
- context_ids: A569, A568, A586, A555, A551, A552, A554, A584
- Pfade: 0
- Tokens ein/aus: 5509 / 362
- Kosten: 0.576 Cent
- Latenz: 3.4 s

### Graph

> **Kurzantwort:** Genannt werden Beteiligungen von Volkswagen an Gotion High-Tech, Mercedes-Benz an Farasis Energy sowie von Xpeng an CALB, Sunwoda und Hive Energy. Bei Mercedes-Benz gibt es außerdem eine Beteiligung an ProLogium; bei Tesla ist in den Quellen keine Beteiligung an einem Zellhersteller belegt.
>
> **Belege:**
> - Volkswagen hat eine Beteiligung an Gotion High-Tech; im Kontext heißt es, Volkswagen sei „the largest shareholder of Gotion High-Tech“ und habe den Anteil auf über 26 Prozent ausgebaut [A568].
> - Mercedes-Benz hält eine Beteiligung an Farasis Energy; dort heißt es, Mercedes habe „an equity stake in China's Farasis Energy“ erworben [A569].
> - Mercedes-Benz ist zudem in ProLogium investiert; die Quellen sprechen von „Mercedes-Benz's investing in ProLogium“ bzw. von einem „strategic investor in ProLogium“ [K663][K665].
> - Xpeng hat in drei Zell-/Batterieunternehmen investiert: CALB, Sunwoda und Hive Energy [K678][K677][K679].
> - IONCHI ist zwar eine Beteiligung von BMW und Mercedes-Benz, wird in den Quellen aber als Lade-JV beschrieben, nicht als Zellhersteller [K699][K698][A566].
>
> **Nicht belegt:** Ob weitere Autohersteller außerhalb der genannten Unternehmen Beteiligungen an Zellherstellern halten, steht in den untersuchten Quellen nicht.

- Kontexte: 30
- context_ids: K704, K715, K674, K676, K741, K678, K699, K698, K659, K660, K661, K662, K663, K665, K675, K677, K679, K685, K686, K693, A568, A569, A551, A554, A566, A545, A547, A557, A586, A555
- Pfade: 6
- Tokens ein/aus: 9132 / 408
- Kosten: 0.905 Cent
- Latenz: 4.9 s
  - Pfad 1: Tesla ←liefert an— CATL —liefert an→ Mercedes-Benz [K704, K715]
  - Pfad 2: Tesla ←liefert an— CATL —liefert an→ BMW [K704, K674]
  - Pfad 3: Tesla ←liefert an— CATL —liefert an→ Volkswagen [K704, K676]
  - Pfad 4: Tesla ←liefert an— Sunwoda ←besitzt beteiligung— Xpeng [K741, K678]
  - Pfad 5: Mercedes-Benz —besitzt beteiligung→ IONCHI ←besitzt beteiligung— BMW [K699, K698]
  - Pfad 6: Mercedes-Benz ←liefert an— CATL —liefert an→ BMW [K715, K674]

## Übersicht

| Nr | Typ | Modus | #Kontexte | #Pfade | Tokens ein/aus | Cent | Latenz s | Korrekt? (Dorian) |
|---|---|---|---|---|---|---|---|---|
| 1 | Direkte Beziehung | rag | 8 | 0 | 5365/384 | 0.575 | 3.7 | |
| 1 | Direkte Beziehung | graph | 29 | 0 | 8592/251 | 0.757 | 2.3 | |
| 2 | Gemeinsamer Zulieferer | rag | 8 | 0 | 4684/386 | 0.525 | 3.5 | |
| 2 | Gemeinsamer Zulieferer | graph | 29 | 2 | 8416/414 | 0.818 | 3.4 | |
| 3 | Indirekte Verbindung ohne direkte Kante | rag | 8 | 0 | 4743/247 | 0.467 | 2.6 | |
| 3 | Indirekte Verbindung ohne direkte Kante | graph | 30 | 2 | 8762/315 | 0.799 | 3.0 | |
| 4 | Paar ohne Verbindung in den Quellen | rag | 8 | 0 | 5357/273 | 0.525 | 3.0 | |
| 4 | Paar ohne Verbindung in den Quellen | graph | 31 | 0 | 9391/291 | 0.835 | 2.8 | |
| 5 | Historisch gegen aktuell | rag | 8 | 0 | 5469/380 | 0.581 | 2.8 | |
| 5 | Historisch gegen aktuell | graph | 31 | 0 | 9472/564 | 0.964 | 4.4 | |
| 6 | Bestandsfrage über mehrere Quellen | rag | 8 | 0 | 5509/362 | 0.576 | 3.4 | |
| 6 | Bestandsfrage über mehrere Quellen | graph | 30 | 6 | 9132/408 | 0.905 | 4.9 | |

| Modus | Summe Cent | Mittel Kontexte | Mittel Tokens ein | Mittel Tokens aus | Mittel Cent | Mittel Latenz s |
|---|---|---|---|---|---|---|
| rag | 3.249 | 8.0 | 5188 | 339 | 0.542 | 3.1 |
| graph | 5.078 | 30.0 | 8961 | 374 | 0.846 | 3.5 |

Gesamtkosten dieses Laufs: 8.327 Cent

## Beobachtungen

Jede Aussage wurde stichprobenartig gegen die Zitate der genannten Kanten (K) und die Abschnitte (A) in `data/recherche.db` geprüft. Einschätzung: korrekt, teilweise oder falsch, nur bezogen auf Belege und die geholten Abschnitte, nicht auf die Wirklichkeit.

| Nr | Typ | RAG | Graph |
|---|---|---|---|
| 1 | Direkt | korrekt: CATL, SVOLT, EVE, Samsung SDI aus A569, A584 | korrekt: gleiche Liste mit Kantenbelegen K674, K675, K711, K722. Kleiner Fehler: nennt Samsung SDI „unscharf belegt“, die Kante K722 ist `belegt`, nur der Zeitbezug ist `unklar` (Zeitbezug mit Gate-Status verwechselt) |
| 2 | Gemeinsamer Zulieferer | korrekt: CATL und Samsung SDI, Belege A569, A584 | korrekt: CATL klar (K674, K715), Samsung SDI mit Vorbehalt. Pfad 2 (BMW und Mercedes-Benz über die Beteiligung an IONCHI, ein Lade-Gemeinschaftsunternehmen) ist belegt (K698, K699, A566), für die Frage nach Zellherstellern aber irrelevant und wurde in der Antwort zu Recht nicht genutzt |
| 3 | Indirekt, keine direkte Kante | teilweise: „keine direkte Beziehung“ stimmt, die Verbindung über CATL und Samsung SDI fehlt, obwohl beide im Kontext stehen | korrekt: zwei Pfade als indirekte Verbindung (BMW ← CATL → Volkswagen, BMW ← Samsung SDI → Volkswagen), direkte Beziehung ausdrücklich „nicht belegt“. Einschränkung: Pfad 2 stützt sich auf eine frühere Lieferung an BMW (A584 „prior contracts“) und einen von Volkswagen nicht bestätigten Vertrag, die Antwort schreibt „hat zuvor beliefert und liefert nun“ und überdehnt damit leicht |
| 4 | Paar ohne Verbindung | korrekt: Fehlt-Satz. Eine Stütze ist ungenau: Tesla und GM seien „unterschiedliche Käufer desselben Standorts“, GM war aber Joint-Venture-Partner, nicht Käufer (A576) | korrekt: Fehlt-Satz, 0 Pfade, Aussagen zu K659, K660, K704, K705, K718, K719 gedeckt (K719 sagt „anchor customer and equity partner“) |
| 5 | Früher gegen heute | falsch in der Zeitzuordnung: nennt CATL und BYD als „früher“, die Quelle beschreibt beide als bestehende Beziehung (A568). Die Heute-Liste (CATL, BYD, Sunwoda, EVE) ist gedeckt | teilweise: Heute-Liste gedeckt (K704, K705, K741, K744). „Früher Panasonic und LG“ ist überdehnt, die Quelle sagt nur, Tesla habe sich im 4680-Programm auf sie gestützt (A545), das ist nicht „historisch“. LG steht außerdem unter früher und heute |
| 6 | Bestand, mehrere Quellen | teilweise: Volkswagen an Gotion, Mercedes an Farasis, Stellantis-CATL-JV gedeckt, ProLogium und Xpeng fehlen | teilweise: zusätzlich Mercedes an ProLogium und Xpeng an CALB, Sunwoda, Hive Energy (alle gedeckt), IONCHI richtig als Nicht-Zellhersteller eingeordnet. Das Stellantis-CATL-JV fehlt. Die 6 gelieferten Pfade sind Rauschen (Tesla ← CATL → Mercedes-Benz usw.), die Antwort nutzt sie nicht, sie kosten nur Kontext |

Auszählung der Selbstbewertung (6 Fragen je Modus): RAG 3 korrekt, 2 teilweise, 1 falsch. Graph 4 korrekt, 2 teilweise, 0 falsch. Mittelkosten RAG 0,54 Cent, Graph 0,85 Cent, Kontexte 8 gegen 30. Gesamtkosten des Laufs 8,3 Cent.

### Was die Pfadsuche gebracht hat
- Frage 3 ist der Fall, für den sie gebaut wurde: RAG sagt „keine direkte Beziehung“ und stoppt, der Graph zeigt zwei belegte Umwege mit je zwei Kanten. Das ist ein echter Unterschied in der Antwortqualität (Antwort A-V4 nennt die Kette ausdrücklich).
- Pfade tauchen nur bei Fragen mit mindestens zwei erkannten Entitäten auf (Fragen 2, 3, 6). Bei Frage 2 war der zweite Pfad belegt, aber unpassend, bei Frage 6 waren alle sechs Pfade unpassend. Die Suche kennt die Art der Frage nicht, das Modell filtert.
- Frage 4: kein Pfad, weil die Extraktion keine Kante „GM kooperiert/liefert mit CATL“ hat. Im Text (A570) steht, dass GM CATL-Zellen importiert, und Tesla bezieht von CATL. Eine Verbindung über CATL ist also im Text, aber nicht in der Karte. Der Graph sagt zu Recht „keine belegte Kante“, aber „keine Verbindung in den Quellen“ wäre zu stark.
- Gleichbleibend: Einzelfakten (Frage 1) und der Fehlt-Fall (Frage 4) bleiben gleich gut, der Graph kostet dort 1,3- bis 1,6-mal so viel.

### Wo der Graph nicht half
- Frage 5: Beide Modi lesen „früher“ aus Formulierungen, die keine Beendigung ausdrücken. In dieser Untersuchung steht keine Kante mit Zeitbezug `historisch` zwischen einem Zellhersteller und Tesla (in Untersuchung 17 gab es sie), deshalb fehlt dem Graph hier sein Vorteil.
- Der Fehler „Zeitbezug `unklar` wird als unscharf belegt gemeldet“ tritt in den Fragen 1 und 2 auf. Er ist harmlos in der Aussage, aber irreführend für die Prüfbarkeit.

## Antwort auf die Leitfrage (aktualisiert, 05.10.2026)

Leitfrage: Wann hilft graphgestützte Suche gegenüber gewöhnlicher RAG, und wann ist sie nur zusätzlicher Aufwand?

Sie hilft, wenn die Antwort eine Verbindung über mehrere Stationen verlangt (Frage 3: zwei belegte Umwege über CATL und Samsung SDI, die RAG nicht findet) und bei Bestandsfragen über mehrere Quellen (Frage 6: mehr gedeckte Beteiligungen als RAG, mit der Einschränkung, dass auch der Graph eine belegte Kante übersah). Sie hilft nicht bei Einzelfakten und beim Fehlt-Fall: gleiche Qualität, rund 1,6-fache Kosten und 3,7-facher Kontext. Wo Kanten fehlen (Frage 4, Tesla und GM über CATL im Text) oder der Zeitbezug in den Daten nicht steht (Frage 5), liefert der Graph nicht mehr als RAG, und seine Fehler stammen aus der Extraktion. Die Pfadsuche ersetzt RAG nicht: Im Test Tesla und EVE Energy (`docs/prompts.md`, A-V4) stand der direkte Vertrag nur im Text, RAG fand ihn, der Graph nicht.

Grenzen: ein Lauf je Frage, sechs Fragen je Modus, Selbstbewertung durch die KI, die Fragen wurden passend zu den Daten gewählt (Frage 3 ist dem Graph günstig gewählt). Das ist ein Hinweis, kein Beweis.
