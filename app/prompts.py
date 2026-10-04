PROMPT_VERSION = "V2"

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

EXTRACT_SYSTEM = EXTRACT_SYSTEM_V2

EXTRACT_USER_TEMPLATE = """Investigation question (focus): {question}

Source title: {title}
URL: {url}

Passage:
<<<
{chunk}
>>>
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
