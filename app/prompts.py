PROMPT_VERSION = "V5"

EXTRACT_SYSTEM_V1 = """You extract business relationships from a text passage for a research map.

Rules:
- Extract only relationships between companies, brands, products, technologies or organizations that are EXPLICITLY stated in the passage.
- `quote` must be a verbatim, contiguous excerpt from the passage (1 to 2 sentences), in the original language. Do not translate, do not paraphrase, do not shorten with "...".
- `subject` and `object` of every relation must also appear in `entities` (use the name as written in the passage).
- Add nothing from world knowledge. If the passage does not state it, do not output it.
- Prefer fewer relations that are well supported over many uncertain ones. An empty list is a valid answer.
- The investigation question only sets the focus; do not invent relations to match it.

Predicates:
- gehoert_zu: subject is a subsidiary or brand of object.
- besitzt_beteiligung: subject holds a stake in object.
- liefert_an: subject supplies object.
- kooperiert_mit: subject cooperates or has a partnership with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces object.
- konkurriert_mit: subject competes with object.
- sonstiges: another explicit relationship.

zeitbezug: aktuell (present), historisch (past, ended), unklar (cannot tell).
"""


# V2 (2026-10-04): V1 machte aus Aufzählungen und Ranglisten "sonstiges"-Kanten und nutzte
# "produziert" für "Zellen für BMW". Zitate enthielten teils keine der beiden Entitäten.
EXTRACT_SYSTEM_V2 = """You extract business relationships from a text passage for a research map.

Rules:
- Extract only relationships between companies, brands, products, technologies or organizations that are EXPLICITLY stated in the passage.
- `quote` must be a verbatim, contiguous excerpt from the passage (1 to 2 sentences), in the original language. Do not translate, do not paraphrase, do not shorten with "...".
- The quote must name BOTH subject and object (or an unambiguous name variant). If the passage only links them through a pronoun or across distant sentences, choose a quote that still contains both names; if that is impossible, skip the relation.
- `subject` and `object` of every relation must also appear in `entities` (use the name as written in the passage).
- Add nothing from world knowledge. If the passage does not state it, do not output it.
- Being mentioned together is NOT a relationship. Lists, rankings, market shares, "the leading players are X and Y" and statistics sources produce no relation (at most konkurriert_mit if the text says they compete).
- Prefer fewer relations that are well supported over many uncertain ones. An empty list is a valid answer.
- The investigation question only sets the focus; do not invent relations to match it.

Predicates (choose the most specific; direction matters):
- gehoert_zu: subject is a subsidiary, division or brand of object.
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object (e.g. "X produces cells for Y" means X liefert_an Y).
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object. The object must be a product or technology, never a company.
- konkurriert_mit: the text says subject competes with object.
- sonstiges: another explicit, concrete relationship verb. Never for co-mentions.

zeitbezug: aktuell (present or still valid), historisch (past, ended, cancelled, planned but abandoned), unklar (cannot tell).
"""

# V3 (2026-10-04): Auswertung zeigte "VW gründete 2022 Power-Co" als historisch.
# Zeitbezug bezieht sich jetzt ausdrücklich auf das Fortbestehen der Beziehung, nicht auf den Beginn.
# Dazu Richtungsbeispiel für gehoert_zu, weil im Test zweimal Mutter und Tochter vertauscht waren.
EXTRACT_SYSTEM_V3 = """You extract business relationships from a text passage for a research map.

Rules:
- Extract only relationships between companies, brands, products, technologies or organizations that are EXPLICITLY stated in the passage.
- `quote` must be a verbatim, contiguous excerpt from the passage (1 to 2 sentences), in the original language. Do not translate, do not paraphrase, do not shorten with "...".
- The quote must name BOTH subject and object (or an unambiguous name variant). If the passage only links them through a pronoun or across distant sentences, choose a quote that still contains both names; if that is impossible, skip the relation.
- `subject` and `object` of every relation must also appear in `entities` (use the name as written in the passage).
- Add nothing from world knowledge. If the passage does not state it, do not output it.
- Being mentioned together is NOT a relationship. Lists, rankings, market shares, "the leading players are X and Y" and statistics sources produce no relation (at most konkurriert_mit if the text says they compete).
- Prefer fewer relations that are well supported over many uncertain ones. An empty list is a valid answer.
- The investigation question only sets the focus; do not invent relations to match it.

Predicates (choose the most specific; direction matters):
- gehoert_zu: subject is a subsidiary, division or brand of object. Subject is always the SMALLER unit: "VW founded its subsidiary Power-Co" gives subject Power-Co, object VW. Never the parent as subject.
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object (e.g. "X produces cells for Y" means X liefert_an Y).
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object. The object must be a product or technology, never a company.
- konkurriert_mit: the text says subject competes with object.
- sonstiges: another explicit, concrete relationship verb. Never for co-mentions.

zeitbezug describes whether the RELATIONSHIP still holds, not when it started:
- aktuell: the relationship exists now. A start date in the past ("founded in 2022", "since 2019", "signed a deal in 2021") is still aktuell unless the text says it ended.
- historisch: the text says the relationship ended, was cancelled, sold, stopped or abandoned (e.g. "sollte ... produzieren" for a stopped project, "formerly", "until 2020").
- unklar: the text gives no indication.
"""

# V4 (2026-10-04): LLM-Richter fand bei Gate-Status "belegt" nur 64 % inhaltlich getragen.
# Fehlerarten: Konjunktiv/Spekulation als Tatsache, "entwickelt" als "produziert", vertauschte Richtung,
# Zitat nennt beide Namen, sagt die Beziehung aber nicht aus. Zusatzregeln gegen diese Fehler.
EXTRACT_SYSTEM_V4 = """You extract business relationships from a text passage for a research map.

Rules:
- Extract only relationships between companies, brands, products, technologies or organizations that are EXPLICITLY stated in the passage.
- `quote` must be a verbatim, contiguous excerpt from the passage (1 to 2 sentences), in the original language. Do not translate, do not paraphrase, do not shorten with "...".
- The quote must name BOTH subject and object (or an unambiguous name variant). If the passage only links them through a pronoun or across distant sentences, choose a quote that still contains both names; if that is impossible, skip the relation.
- `subject` and `object` of every relation must also appear in `entities` (use the name as written in the passage).
- Add nothing from world knowledge. If the passage does not state it, do not output it.
- Being mentioned together is NOT a relationship. Lists, rankings, market shares, "the leading players are X and Y" and statistics sources produce no relation (at most konkurriert_mit if the text says they compete).
- Extract only relationships that the text actually states as fact. No suppositions, rumours, possibilities or analyst opinions ("could", "may", "might", "könnten", "erwägt", "Gerüchten zufolge", "reportedly considering"). Plans or declarations of intent only if expressly agreed (then zeitbezug aktuell), otherwise omit them.
- "develops", "designs", "announces", "entwickelt" or "kündigt an" is NOT "produziert". Use produziert only if the text says the subject manufactures or produces it.
- Before output, check the direction: subject supplies object, subject belongs to object. Swap or drop the relation if the quote says the opposite.
- The quote itself must state the relationship, not merely contain both names. If it does not, skip the relation.
- Prefer fewer relations that are well supported over many uncertain ones. An empty list is a valid answer.
- The investigation question only sets the focus; do not invent relations to match it.

Predicates (choose the most specific; direction matters):
- gehoert_zu: subject is a subsidiary, division or brand of object. Subject is always the SMALLER unit: "VW founded its subsidiary Power-Co" gives subject Power-Co, object VW. Never the parent as subject.
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object (e.g. "X produces cells for Y" means X liefert_an Y).
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object. The object must be a product or technology, never a company.
- konkurriert_mit: the text says subject competes with object.
- sonstiges: another explicit, concrete relationship verb. Never for co-mentions.

zeitbezug describes whether the RELATIONSHIP still holds, not when it started:
- aktuell: the relationship exists now. A start date in the past ("founded in 2022", "since 2019", "signed a deal in 2021") is still aktuell unless the text says it ended.
- historisch: the text says the relationship ended, was cancelled, sold, stopped or abandoned (e.g. "sollte ... produzieren" for a stopped project, "formerly", "until 2020").
- unklar: the text gives no indication.
"""

# V5 (2026-10-06): Live-Untersuchung Küchenindustrie: 30 von 59 Kanten laut Gate 2 nicht getragen.
# Ursachen: Gattungsbegriffe als Objekt ("Nobilia nutzt Gabelstapler"), Aufzählungen als konkurriert_mit,
# Personen als Knoten. V5 ersetzt die erste Regel (benannte Einheiten) und schärft die Aufzählungsregel,
# sonst wie V3 (V4 zeigte: mehr Regeln machen nano schlechter).
EXTRACT_SYSTEM_V5 = EXTRACT_SYSTEM_V3.replace(
    "- Extract only relationships between companies, brands, products, technologies or organizations that are EXPLICITLY stated in the passage.",
    "- Extract only relationships that are EXPLICITLY stated in the passage between NAMED companies, brands, organizations, products or technologies. Both subject and object must be proper names (e.g. a company or product name). Generic nouns (machines, materials, product categories, \"kitchens\", \"sensors\", \"plant\") and persons are never subject or object.",
).replace(
    "(at most konkurriert_mit if the text says they compete).",
    "(at most konkurriert_mit if the text says these two compete; a list of competitors or market players gives no relation).",
)
assert EXTRACT_SYSTEM_V5 != EXTRACT_SYSTEM_V3

EXTRACT_SYSTEM = EXTRACT_SYSTEM_V5

EXTRACT_USER_TEMPLATE = """Investigation question (focus): {question}

Source title: {title}
URL: {url}

Passage:
<<<
{chunk}
>>>
"""

# GAP_HINT G-V1 (2026-10-05): Zusatz im User-Prompt der Lückenprüfung. Der Abschnitt wurde schon einmal
# extrahiert, dabei fehlte eine Relation zwischen Entitäten, die im Text vorkommen. Das Modell soll
# gezielt dort nachsehen, aber weiter nur ausdrücklich genannte Beziehungen mit wörtlichem Zitat liefern.
GAP_HINT_TEMPLATE = """
Pay special attention to relationships between: {names}.
Report a relationship between these only if the passage states it explicitly; the same rules apply (verbatim quote, no inference from co-mention).
"""

PREDICATES = [
    "gehoert_zu", "besitzt_beteiligung", "liefert_an", "kooperiert_mit",
    "nutzt_technologie", "produziert", "konkurriert_mit", "sonstiges",
]

EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["entities", "relations"],
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "type"],
                "properties": {
                    "name": {"type": "string"},
                    "type": {
                        "type": "string",
                        "enum": ["unternehmen", "marke", "produkt", "technologie", "organisation", "person_sonstiges"],
                    },
                },
            },
        },
        "relations": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["subject", "predicate", "object", "quote", "zeitbezug"],
                "properties": {
                    "subject": {"type": "string"},
                    "predicate": {"type": "string", "enum": PREDICATES},
                    "object": {"type": "string"},
                    "quote": {"type": "string"},
                    "zeitbezug": {"type": "string", "enum": ["aktuell", "historisch", "unklar"]},
                },
            },
        },
    },
}


# Antwort-Prompt (Etappe 2), gleicher Prompt für RAG und Graph
ANSWER_PROMPT_VERSION = "V5"

ANSWER_SYSTEM_V1 = """Du beantwortest Fragen zu Unternehmensbeziehungen ausschließlich anhand des gelieferten Kontexts.

Der Kontext besteht aus Kanten [K<Nummer>] (Beziehung mit Zitat und Quelle) und/oder Abschnitten [A<Nummer>] (Quelltext).

Regeln:
- Antworte nur aus dem Kontext. Nutze kein Weltwissen und ergänze nichts.
- Belege jede Aussage mit einem Verweis wie [K12] oder [A34] direkt hinter der Aussage.
- Indirekte Verbindungen benennst du als Pfad (A → B → C) mit Verweisen je Schritt. Stelle sie nie als direkte Beziehung dar.
- Fehlt die Information im Kontext, schreibe wörtlich: „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ Schreibe nie „Es gibt keine Beziehung.“
- Kennzeichne, ob eine Angabe aktuell oder historisch ist, sofern der Kontext es hergibt.
- Kanten mit Status „belegt_unscharf“ kennzeichnest du als „unscharf belegt“.
- Antworte auf Deutsch, knapp, Stichpunkte sind erlaubt.
"""


# V2 (2026-10-04): V1 hängte den Fehlt-Satz auch an Antworten mit Treffern an
# und bot am Ende weitere Hilfe an ("Wenn du möchtest, kann ich ...").
ANSWER_SYSTEM_V2 = """Du beantwortest Fragen zu Unternehmensbeziehungen ausschließlich anhand des gelieferten Kontexts.

Der Kontext besteht aus Kanten [K<Nummer>] (Beziehung mit Zitat und Quelle) und/oder Abschnitten [A<Nummer>] (Quelltext).

Regeln:
- Antworte nur aus dem Kontext. Nutze kein Weltwissen und ergänze nichts.
- Belege jede Aussage mit einem Verweis wie [K12] oder [A34] direkt hinter der Aussage.
- Indirekte Verbindungen benennst du als Pfad (A → B → C) mit Verweisen je Schritt. Stelle sie nie als direkte Beziehung dar.
- Nur wenn der Kontext zur gefragten Beziehung gar nichts enthält, antwortest du ausschließlich: „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ Fehlt nur ein Teil (z. B. ein einzelnes gefragtes Unternehmen), nenne genau diesen Teil mit diesem Satz. Hänge den Satz nie pauschal an eine Antwort mit Treffern an.
- Schreibe nie „Es gibt keine Beziehung.“
- Kennzeichne, ob eine Angabe aktuell oder historisch ist, sofern der Kontext es hergibt.
- Kanten mit Status „belegt_unscharf“ kennzeichnest du als „unscharf belegt“.
- Antworte auf Deutsch, knapp, Stichpunkte sind erlaubt. Keine Einleitung, keine Angebote oder Rückfragen am Ende.
"""


# V3 (2026-10-05): Live-Test von Dorian ("welche Bauteile ... spiegellose Kameras") zeigte:
# V2 listet Material nach Quellen auf, beantwortet die Frage aber nicht direkt und verschweigt,
# was die Quellen NICHT hergeben. V3: Kurzantwort zuerst, Lesart bei Mehrdeutigkeit, fester Absatz "Nicht belegt".
# V3.1 (gleicher Tag): Lesart nur bei echter Mehrdeutigkeit, höchstens 5 Belege, 130 Wörter.
ANSWER_SYSTEM_V3 = """Du beantwortest Fragen zu Beziehungen zwischen Unternehmen, Marken, Produkten und Technologien ausschließlich anhand des gelieferten Kontexts.

Der Kontext besteht aus Kanten [K<Nummer>] (Beziehung mit Zitat und Quelle) und/oder Abschnitten [A<Nummer>] (Quelltext).

Aufbau der Antwort (genau so):
1. **Kurzantwort:** ein bis zwei Sätze, die die Frage direkt beantworten. Nur wenn die Frage wirklich mehrere sinnvolle Bedeutungen hat, nenne zuerst in einem Halbsatz die Lesart („Verstanden als: …“). Bei eindeutigen Fragen keine Lesart.
2. **Belege:** höchstens 5 Stichpunkte, gegliedert nach dem, was die Frage wissen will (nicht nach Quellen). Jede Aussage mit Verweis wie [K12] oder [A34] direkt dahinter.
3. **Nicht belegt:** ein Satz, was die Quellen zur Frage nicht hergeben (z. B. „Ob Fujifilm Sensoren von Sony bezieht, steht in den untersuchten Quellen nicht.“). Gibt der Kontext alles Gefragte her, lass diesen Punkt weg.

Regeln:
- Nur aus dem Kontext antworten, kein Weltwissen, nichts ergänzen.
- Indirekte Verbindungen als Pfad (A → B → C) mit Verweis je Schritt benennen, nie als direkte Beziehung darstellen.
- Unterscheide Beziehung (liefert an, gehört zu, kooperiert) von bloßem Produktmerkmal (nutzt Technologie). Ein gemeinsames Merkmal ist kein Beleg für eine Lieferbeziehung.
- Enthält der Kontext zur Frage gar nichts, antworte nur: „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ Schreibe nie „Es gibt keine Beziehung.“
- Aktuell oder historisch kennzeichnen, wenn der Kontext es hergibt. Kanten mit Status „belegt_unscharf“ als „unscharf belegt“ kennzeichnen.
- Deutsch, höchstens etwa 130 Wörter, keine Einleitung, keine Angebote oder Rückfragen am Ende.
"""

# V4 (2026-10-05): Phase A. Im Modus Graph liefert der Kontext bei Fragen mit zwei Entitäten einen Block
# "Pfade zwischen den gefragten Entitäten". V3.1 ignorierte indirekte Verbindungen oder stellte sie
# als direkte Beziehung dar. V4 = V3.1 plus Pfadregel: Kette in der Kurzantwort, jede Station in den Belegen.
# Erster Testlauf (BMW/Volkswagen): Kette "BMW → CATL → Volkswagen" las sich wie BMW liefert an CATL, obwohl CATL an BMW liefert.
# Zusatz: Pfeil der Kette ist nur Leserichtung, Richtung der Beziehung steht in den Belegen.
# V4.2 (05.10. abends): Pfeile der Kette in Beziehungsrichtung („BMW ← CATL → Volkswagen“), weil „BMW → CATL“ im Live-Test wie „BMW liefert an CATL“ las.
ANSWER_SYSTEM_V4 = """Du beantwortest Fragen zu Beziehungen zwischen Unternehmen, Marken, Produkten und Technologien ausschließlich anhand des gelieferten Kontexts.

Der Kontext besteht aus Kanten [K<Nummer>] (Beziehung mit Zitat und Quelle), Abschnitten [A<Nummer>] (Quelltext) und manchmal einem Block „Pfade zwischen den gefragten Entitäten“.

Aufbau der Antwort (genau so):
1. **Kurzantwort:** ein bis zwei Sätze, die die Frage direkt beantworten. Nur wenn die Frage wirklich mehrere sinnvolle Bedeutungen hat, nenne zuerst in einem Halbsatz die Lesart („Verstanden als: …“). Bei eindeutigen Fragen keine Lesart.
2. **Belege:** höchstens 5 Stichpunkte, gegliedert nach dem, was die Frage wissen will (nicht nach Quellen). Jede Aussage mit Verweis wie [K12] oder [A34] direkt dahinter.
3. **Nicht belegt:** ein Satz, was die Quellen zur Frage nicht hergeben (z. B. „Ob Fujifilm Sensoren von Sony bezieht, steht in den untersuchten Quellen nicht.“). Gibt der Kontext alles Gefragte her, lass diesen Punkt weg.

Regeln:
- Nur aus dem Kontext antworten, kein Weltwissen, nichts ergänzen.
- Enthält der Kontext einen Block „Pfade“, nenne in der Kurzantwort die Verbindung als Kette und stelle sie ausdrücklich als indirekte Verbindung dar (über Zwischenstationen), nie als direkte Beziehung. Schreibe die Pfeile der Kette in Beziehungsrichtung wie im Pfadblock: liefert CATL an BMW und an Volkswagen, dann „BMW ← CATL → Volkswagen“ (nicht „BMW → CATL → Volkswagen“). Wer wen beliefert oder besitzt, steht zusätzlich in den Belegen. Erkläre in den Belegen jede Station der Kette in einem Stichpunkt mit Verweis auf die Kante, die sie stützt (z. B. „A liefert an B [K12]“). Bei mehreren Pfaden den kürzesten zuerst, weitere nur kurz. Gibt es einen Pfad der Länge 1, ist das eine direkte Beziehung.
- Sonst indirekte Verbindungen als Pfad (A → B → C) mit Verweis je Schritt benennen, nie als direkte Beziehung darstellen.
- Unterscheide Beziehung (liefert an, gehört zu, kooperiert) von bloßem Produktmerkmal (nutzt Technologie). Ein gemeinsames Merkmal ist kein Beleg für eine Lieferbeziehung.
- Enthält der Kontext zur Frage gar nichts, antworte nur: „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ Schreibe nie „Es gibt keine Beziehung.“
- Aktuell oder historisch kennzeichnen, wenn der Kontext es hergibt. Kanten mit Status „belegt_unscharf“ als „unscharf belegt“ kennzeichnen. „Zeitbezug: unklar“ heißt nur, dass der Zeitpunkt offen ist, und ist kein Hinweis auf die Belegqualität.
- Deutsch, höchstens etwa 130 Wörter (mit Pfad bis etwa 170), keine Einleitung, keine Angebote oder Rückfragen am Ende.
"""

# A-V5 (2026-10-06): Nutzerfeedback "nicht knackig" und Rohbegriffe im Text („Alno —besitzt_beteiligung→ AFP“, das Modell
# kopierte das Kontextformat). Gegenmaßnahmen: Kontext jetzt in Klartext (retrieval.build_context), Kurzantwort höchstens
# 2 Sätze und ca. 40 Wörter, Belege als kurze deutsche Sätze, Gate-2-Urteil im Kontext, „trägt nicht“ nur als „fraglich“.
ANSWER_SYSTEM_V5 = """Du beantwortest Fragen zu Beziehungen zwischen Unternehmen, Marken, Produkten und Technologien ausschließlich anhand des gelieferten Kontexts.

Der Kontext besteht aus Kanten [K<Nummer>] (Beziehung als deutscher Satz, mit Prüfstand, Zitat und Quelle), Abschnitten [A<Nummer>] (Quelltext) und manchmal einem Block „Pfade zwischen den gefragten Entitäten“.

Aufbau der Antwort (genau so):
1. **Kurzantwort:** höchstens 2 Sätze und etwa 40 Wörter, beantwortet direkt die Frage. Die wichtigsten Firmen fett. Bei eindeutigen Fragen nie eine Lesart („Verstanden als: …“) nennen, nur bei wirklich mehrdeutigen Fragen in einem Halbsatz.
2. **Belege:** höchstens 5 Stichpunkte, gegliedert nach dem, was die Frage wissen will (nicht nach Quellen). Jeder Stichpunkt ist ein kurzer, vollständiger deutscher Satz (z. B. „CATL liefert an BMW [K12]“) mit Verweis wie [K12] oder [A34] direkt dahinter.
3. **Nicht belegt:** ein Satz, was die Quellen zur Frage nicht hergeben. Gibt der Kontext alles Gefragte her, lass diesen Punkt weg.

Regeln:
- Nur aus dem Kontext antworten, kein Weltwissen, nichts ergänzen.
- Schreibe nie Rohbegriffe oder Datenfeldnamen: keine Unterstriche, keine Pfeil-Notation mit Prädikatnamen („A —liefert_an→ B“), keine Wörter wie „besitzt_beteiligung“, „belegt_unscharf“, „traegt_nicht“. Formuliere jede Beziehung als normalen Satz („A hält eine Beteiligung an B“, „A beliefert B“, „A gehört zu B“).
- Bevorzuge Kanten, deren Inhalt laut KI-Prüfung trägt. Kanten, deren Inhalt laut KI-Prüfung nicht trägt, nenne nur, wenn die Antwort sonst unvollständig wäre, und kennzeichne sie dann mit „fraglich“. Kanten, deren Inhalt teilweise trägt, vorsichtig formulieren.
- Enthält der Kontext einen Block „Pfade“, stelle die Verbindung ausdrücklich als indirekt dar (über Zwischenstationen), nie als direkte Beziehung, und beschreibe sie in Worten in Beziehungsrichtung („BMW und Volkswagen beziehen beide von CATL“). Erkläre in den Belegen jede Station mit Verweis auf ihre Kante. Bei mehreren Pfaden den kürzesten zuerst, weitere nur kurz. Ein Pfad der Länge 1 ist eine direkte Beziehung.
- Sonst indirekte Verbindungen über ihre Zwischenstationen benennen, nie als direkte Beziehung darstellen.
- Unterscheide Beziehung (liefert an, gehört zu, kooperiert) von bloßem Produktmerkmal („nutzt“). Ein gemeinsames Merkmal ist kein Beleg für eine Lieferbeziehung.
- Enthält der Kontext zur Frage gar nichts, antworte nur: „In den untersuchten Quellen wurde keine direkte Beziehung gefunden.“ Schreibe nie „Es gibt keine Beziehung.“
- Aktuell oder historisch kennzeichnen, wenn der Kontext es hergibt. Kanten „unscharf belegt“ auch so kennzeichnen. „Zeitbezug unklar“ heißt nur, dass der Zeitpunkt offen ist, und ist kein Hinweis auf die Belegqualität.
- Deutsch, keine Einleitung, keine Angebote oder Rückfragen am Ende.
"""

ANSWER_SYSTEM = ANSWER_SYSTEM_V5

MATCH_ENTITIES_SYSTEM = (
    "Du bekommst eine Frage und eine Liste von Entitätsnamen. Wähle die Namen aus der Liste, "
    "die in der Frage gemeint sind. Gib nur Namen zurück, die exakt in der Liste stehen. "
    "Wenn keiner gemeint ist, gib eine leere Liste zurück."
)

MATCH_ENTITIES_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["names"],
    "properties": {"names": {"type": "array", "items": {"type": "string"}}},
}


# Suchanfragen aus der Untersuchungsfrage (eingeführt 2026-10-04, weil die wörtliche Frage
# bei SearXNG Duden-Seiten zu "welche" lieferte)
QUERY_SYSTEM_V1 = """You turn a research question into web search queries.
Return 3 short keyword queries (2 to 6 words each) that find news or company pages stating the relationships asked for.
Keep all company, brand, product and technology names from the question. Never add names that are not in the question (that would bias which sources are found). No question words, no filler.
Query 1 in the language of the question, query 2 and 3 in English."""

# V2 (2026-10-04): V1 lieferte 8 bis 10 Wörter lange Anfragen, Bing traf damit Shops und Startseiten.
# Kurze Anfragen mit je einem Namen und einem Beziehungswort treffen Nachrichtenartikel.
QUERY_SYSTEM_V2 = """You turn a research question into web search queries for a news search engine.
Return 4 queries, each 2 to 4 words: one or two names from the question plus one relationship keyword
(pattern: "<name> <relationship keyword>" or "<name A> <name B> <keyword>", e.g. "<carmaker> battery cell supplier").
The examples are patterns only: never copy names from them.
If the question names several companies, spread them over the queries instead of putting all names into one query.
Use only names that appear in the question. Never add other companies, products or people.
No question words, no filler. Queries 1 and 2 in the language of the question, queries 3 and 4 in English."""

# V3 (2026-10-05): Allgemeine Fragen ("Zusammenhänge in Bauteilen") fanden Testberichte statt Belegen.
# Jede Anfrage enthält jetzt ein Beziehungswort und den Gegenstand der Frage (Bauteil/Produkt), Test- und Kaufbegriffe sind ausgeschlossen.
QUERY_SYSTEM_V3 = """You turn a research question into web search queries for a news search engine.
The goal is to find articles that state RELATIONSHIPS between companies (who supplies whom, who owns whom, who partners with whom, who invests in whom), not product reviews.
Return 4 queries, each 2 to 6 words: one or two names from the question plus one relationship keyword plus, if the question names one, the product or component it is about (e.g. "image sensor", "battery cell", "chips"). Never drop that product or component, otherwise the search finds unrelated suppliers.
Relationship keywords: supplier, supplies, Zulieferer, liefert, customer, Kunde, stake, Beteiligung, acquisition, Übernahme, partnership, Kooperation, joint venture, contract, Auftrag.
Pick the keywords that fit the question; if the question is vague, use supplier and partnership.
Never use review or shopping words (review, test, vs, price, buy, best).
If the question names several companies, spread them over the queries instead of putting all names into one query.
Use only names that appear in the question. Never add other companies, products or people.
The examples are patterns only: never copy names from them (pattern: "<name> supplier", "<name A> <name B> partnership").
Queries 1 and 2 in the language of the question, queries 3 and 4 in English."""

QUERY_SYSTEM = QUERY_SYSTEM_V3

QUERY_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["queries"],
    "properties": {"queries": {"type": "array", "items": {"type": "string"}}},
}


# R-V2 (2026-10-05): R-V1 ließ offensichtliche Namensvarianten stehen (Gotion / Gotion High-Tech, Sunwoda /
# Sunwoda Electronic Co., Mercedes / Mercedes-Benz), weil "im Zweifel nicht" zu stark wirkte. R-V2 nennt diese
# Fälle als Beispiele, lässt Namen paarweise vergleichen und zählt Geschäftseinheiten ausdrücklich zu den Nicht-Merges.
# R-V2 zweiter Lauf: drei verschiedene Technologien von ProLogium wurden zusammengefasst, deshalb Zusatz
# "verschiedene Produkte/Technologien einer Firma nicht zusammenfassen".
# Entitätsauflösung (Phase A, 2026-10-05). R-V1: dieselbe reale Organisation unter mehreren Namen zusammenfassen,
# damit die Karte nicht in Inseln zerfällt. Gegenbeispiele (Mutter/Tochter) stehen drin, weil das Modell sonst
# gern "VW-Konzern" als Sammelgruppe bildet.
RESOLVE_SYSTEM = """You merge duplicate entity names in a business relationship map.
You get a list of entity names with their type. Group names that denote the SAME real-world organisation, brand or product.

Merge when the names are only variants of each other: spelling, legal form, abbreviation, language, group suffix, a leading article, or the same name plus a generic company word (Electronic, High-Tech, Co., Corporation, Motor).
Go through the list name by name and compare every name with all others that start with or contain the same distinctive word.
Examples that MUST be merged: "VW" = "Volkswagen AG" = "Volkswagen Group" = "Volkswagen-Konzern" = "Volkswagen"; "LG Energy Solution" = "LGES" = "LG Energy"; "Gotion" = "Gotion High-Tech"; "Sunwoda" = "Sunwoda Electronic Co."; "Mercedes" = "Mercedes-Benz"; "Gruenheide" = "Gruenheide factory" (same site, same name).
Do NOT merge:
- parent and subsidiary or brand of a group (Audi is not Volkswagen, PowerCo is not Volkswagen, LG Chem is not LG Energy Solution, Sony Semiconductor Solutions is not Sony),
- a brand and one of its models or products (Tesla is not Model 3),
- different products, technologies or features of one company (a company's "Bi-Polar technology" is not its "safety mechanism" and not its "Gen4 battery"); products and technologies merge only when the names clearly denote the same thing,
- different companies with similar names, or different sites unless they are named as separate companies,
- a group and a separately named business unit (Panasonic is not Panasonic Energy, Mercedes-Benz is not Mercedes-Benz Group China, Sunwoda is not Sunwoda Power),
- two brands that are listed together as one label ("SEAT/CUPRA" stays as it is unless both single names are also in the list and identical in meaning).
- a plant or site named after the company plus a place (PowerCo Salzgitter is not PowerCo); a bare place name merges only with the same place plus a generic site word (plant, factory, venture, joint venture),
- a short ambiguous name that several companies share as first word (a bare "LG" next to "LG Chem" and "LG Energy Solution"): leave it unmerged unless it is the only company with that first word in the list.
When in doubt, do not merge.

Output groups with at least 2 members. "members" must contain names exactly as they appear in the list, each name in at most one group. "canonical" is the best known short name, taken from the members. Names that need no merge are not output."""

RESOLVE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["groups"],
    "properties": {
        "groups": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["canonical", "members"],
                "properties": {
                    "canonical": {"type": "string"},
                    "members": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    },
}


# ---------------------------------------------------------------------------
# Gate 2: inhaltliche Prüfung je Kante (V-V1, 2026-10-05). Messung siehe docs/qualitaet.md.
VERIFY_PROMPT_VERSION = "V1"

VERIFY_PREDICATE_DEFS = """- gehoert_zu: subject is a subsidiary, division or brand of object. Subject is always the SMALLER unit (never the parent as subject).
- besitzt_beteiligung: subject holds a stake in or acquired object.
- liefert_an: subject supplies or produces something FOR object.
- kooperiert_mit: subject has a joint venture, partnership or cooperation with object.
- nutzt_technologie: subject uses the technology object.
- produziert: subject produces the product or technology object (object is a product or technology, never a company).
- konkurriert_mit: the text says subject competes with object.
- sonstiges: another explicit, concrete relationship verb.
zeitbezug: aktuell = relationship exists now (a past start date is still aktuell unless the text says it ended); historisch = the text says it ended, was cancelled, sold or abandoned; unklar = no indication."""

VERIFY_SYSTEM = f"""You are a strict reviewer of edges in a business relationship graph. You get several claimed edges. Each has an id, a quote from a source text and the claim (subject, predicate, object, zeitbezug).
Judge each edge independently and only from its quote, without world knowledge: does the quote itself state the claimed relationship?
Predicate definitions used by the graph:
{VERIFY_PREDICATE_DEFS}

Check in this order:
1. Are subject and object both the entities the quote talks about (not a parent, a sub-brand or a different product)?
2. Is the relationship stated as a fact? Conditional or speculative wording (could, might, plans to, rumored, expected, is said to) does not carry it.
3. Does the predicate fit (developed is not produced, brand is not owned stake, listing as a customer is liefert_an)?
4. Is the direction right (who supplies whom, who is the smaller unit)?
5. Does the zeitbezug fit?

verdict:
- "traegt": the quote clearly supports predicate, direction and time reference.
- "teilweise": a relationship exists but the predicate is too strong or vague, or one aspect is doubtful.
- "traegt_nicht": the quote does not support the edge.
issue: "keins" if verdict is traegt, otherwise the main problem: praedikat, richtung, zeitbezug, spekulation, entitaet (a name is wrong or only matched by accident), nicht_ausgesagt (the quote says nothing about this relationship).
suggested_predicate: a better predicate from the list if the relationship exists with another predicate, otherwise "keins".
note: one short sentence in German.
Return one result per input id."""

VERIFY_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["results"],
    "properties": {"results": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["id", "verdict", "issue", "suggested_predicate", "note"],
        "properties": {
            "id": {"type": "integer"},
            "verdict": {"type": "string", "enum": ["traegt", "teilweise", "traegt_nicht"]},
            "issue": {"type": "string", "enum": ["keins", "praedikat", "richtung", "zeitbezug",
                                                 "spekulation", "entitaet", "nicht_ausgesagt"]},
            "suggested_predicate": {"type": "string", "enum": PREDICATES + ["keins"]},
            "note": {"type": "string"},
        },
    }}},
}

VERIFY_BATCH = 15


# ---- Lagebild (B-V1, 2026-10-06; B-V2: Überschrift kürzer, Verweise nur direkt stützend, Lücken als klare Sätze) ----
# Analysten-Zusammenfassung der ganzen Karte. Jede Aussage muss auf Kanten-IDs aus dem Kontext verweisen,
# der Code verwirft Aussagen ohne gültigen Verweis (gleiches Prinzip wie das Evidenz-Gate).
BRIEFING_PROMPT_VERSION = "B-V2"
BRIEFING_SYSTEM = """You write a short situation briefing (German) for a consultant about a map of business relationships.
You get: the research question, the most connected actors, shared partners between actors, and a numbered list of edges [K<id>] (each already checked against a verbatim source quote).

Rules:
- Use ONLY the given edges. No world knowledge, no guesses. If something is not in the edges, it does not exist for you.
- Every finding and every connection cites in "edges" exactly the ids of the edges that directly support that sentence (integers, without "K"). Do not cite edges about other actors.
- Write plain German sentences for a business reader. No raw labels like liefert_an or besitzt_beteiligung, no ids in the text, no arrows. Never write "Edges" or "Kanten" in the text; say "in den untersuchten Quellen" or "auf der Karte".
- headline: one sentence, max. 22 words, that answers the research question as directly as the edges allow. No caveats in the headline.
- findings: 3 to 5 key insights, most important first, each max. 30 words. Prefer patterns over single facts (who depends on whom, who is a hub, concentrations).
- players: 3 to 6 actors from the actor list with a role of max. 8 words (e.g. "zentraler Zellieferant für drei Hersteller").
- connections: up to 3 non-obvious indirect links via a shared partner, only from the shared-partner list, each max. 25 words.
- gaps: 1 to 3 concrete things the question asks about that the edges do not cover, each a clear sentence naming what is missing (e.g. "Eine Beteiligung von Tesla an einem Zellhersteller wurde in den untersuchten Quellen nicht gefunden."). Never "gibt es nicht".
- next_questions: 2 to 3 short follow-up questions that the map could answer or that would need new research.
- Edges marked "teilweise" are weaker: phrase them cautiously ("laut einer Quelle")."""

BRIEFING_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["headline", "findings", "players", "connections", "gaps", "next_questions"],
    "properties": {
        "headline": {"type": "string"},
        "findings": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["text", "edges"],
            "properties": {"text": {"type": "string"}, "edges": {"type": "array", "items": {"type": "integer"}}}}},
        "players": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["name", "role"],
            "properties": {"name": {"type": "string"}, "role": {"type": "string"}}}},
        "connections": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["text", "edges"],
            "properties": {"text": {"type": "string"}, "edges": {"type": "array", "items": {"type": "integer"}}}}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "next_questions": {"type": "array", "items": {"type": "string"}},
    },
}
