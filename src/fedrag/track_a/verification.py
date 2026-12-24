"""Local extractive checks. No labels, reference pages or model requests."""

import re
import unicodedata

from ..schema import words

VERSION = "track-a.extractive.v1"
# Direction matters. A paraphrase is allowed only in a complete relation frame.
ROLES = {
    "plays": ("plays|portrays", "played|portrayed"),
    "played": ("played|portrayed", "played|portrayed"),
    "wrote": ("wrote|authored", "written|authored"),
    "authored": ("wrote|authored", "written|authored"),
    "directed": ("directed", "directed"),
    "founded": ("founded|established", "founded|established"),
    "invented": ("invented", "invented"),
    "composed": ("composed", "composed"),
}
FUNCTION = set(
    "a an the who whom which what where when how is are was were of to for in at on does do did by has have".split()
)
NEGATIVE = re.compile(
    r"\b(?:not|never|no|neither|nor|without|allegedly|rumored|possibly|might|could|if)\b|n't\b"
)


def canonical(text):
    return " ".join(
        unicodedata.normalize("NFKC", text).lower().replace("’", "'").split()
    )


def literal(value, text):
    # Preserve punctuation, signs and internal word boundaries, including decimals.
    return (
        re.search(
            r"(?<!\w)(?<!\d[.,])(?<![+−-])"
            + re.escape(canonical(value))
            + r"(?!\w|[.,]\d)",
            canonical(text),
        )
        is not None
    )


def frame(question, clause, value):
    """True or False for recognized relations, None for the H4-only path."""
    q = canonical(question).rstrip("?").strip()
    a = re.escape(canonical(value))
    role = re.fullmatch(r"who (\w+) (?:the )?(.+)", q)
    if role and role[1] in ROLES:
        active, passive = ROLES[role[1]]
        subject = re.escape(role[2])
        # An article and a descriptive modifier can intervene before the object.
        obj = rf"(?:the )?(?:original )?{subject}"
        pattern = (
            rf"(?:{a} (?:{active}) {obj}|{obj} (?:was |were |is )?(?:{passive}) by {a})"
        )
    elif attribute := re.fullmatch(r"what (?:is|was) the (.+?) of (.+)", q):
        prop, subject = map(re.escape, attribute.groups())
        label = rf"(?:the {prop} of {subject}|{subject}'s {prop})"
        pattern = rf"(?:{label} (?:is|was) {a}|{a} (?:is|was) the {prop} of {subject})"
    else:
        event = re.fullmatch(
            r"(when|where) (?:was|is) (.+) (born|founded|established|released|published)",
            q,
        )
        if not event:
            return None
        date = bool(
            re.search(
                r"\d|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b",
                canonical(value),
            )
        )
        if (event[1] == "when") != date:
            return False
        pattern = rf"{re.escape(event[2])} (?:was |is )?{event[3]} (?:on|in|at) {a}"
    return (
        re.match(rf"^(?:the )?{pattern}(?=$|[,.]| (?:in|on|at|during|from) )", clause)
        is not None
    )


def check(question, value, passages, historical):
    if not passages or not words(value):
        return "missing"
    anchors = set(words(question)) - FUNCTION
    if not anchors or NEGATIVE.search(canonical(question)):
        return "ambiguous"
    for passage in passages:
        if not literal(value, passage):
            return "nonliteral"
        for clause in re.split(
            r"(?<=[.!?])\s+|[;\n]|\s+(?:but|whereas|while)\s+", passage, flags=re.I
        ):
            clause = canonical(clause)
            if not literal(value, clause) or NEGATIVE.search(clause):
                continue
            match = frame(question, clause, value)
            if match is True:
                break
            if match is None and historical:
                # Keep H4 for other questions and require co-located subject and
                # attribute cues outside the proposed answer itself.
                rest = clause.replace(canonical(value), " ")
                if anchors <= set(words(rest)) and not re.search(
                    r"\b(?:and|or)\b|,", rest
                ):
                    break
        else:
            return "relation"
    return "supported"
