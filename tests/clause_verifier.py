"""Deterministic, test-only verification after the historical client gates."""

import re
from dataclasses import dataclass
from decimal import Decimal

from verifier_panels import Input

from fedrag.track_a.verification import canonical, literal


@dataclass(frozen=True)
class Role:
    active: str
    passive: str
    agent: str
    product: str
    base: str


ILLUSTRATION = Role(
    "illustrated",
    "illustrated",
    "illustrator",
    r"illustrations?|artwork|drawings?|pictures?|art",
    "illustrate",
)
ROLES = (
    ILLUSTRATION,
    Role("designed", "designed", "designer|architect", "design|plans", "design"),
    Role("wrote|authored", "written|authored", "author|writer", "text", "write"),
    Role("composed", "composed", "composer", "music|score", "compose"),
    Role("founded|established", "founded|established", "founder", "", "found"),
    Role("directed", "directed", "director", "", "direct"),
)
DIMENSIONS = {
    "deep": "depth",
    "wide": "width",
    "long": "length",
    "high": "height",
    "tall": "height",
}
UNITS = r"(?:metres?|meters?|centimetres?|centimeters?|kilometres?|kilometers?|feet|foot|inches|m|km|cm|ft)"
MEASURE = rf"[0-9]+(?:\.[0-9]+)? {UNITS}"
PERSON = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[-'’][^\W\d_]+)*"
DENY = re.compile(
    r"\b(?:not|never|no|none|neither|nor|without|except|rather than|denied|denies|"
    r"false|incorrect|wrong|untrue|mistaken|refuted|disputed|debunked|retracted|"
    r"alleged(?:ly)?|rumou?rs?|rumou?red|possibly|possible|perhaps|probably|"
    r"purportedly|reportedly|apparently|likely|allegations?|claims?|claimed|"
    r"uncertain|unconfirmed|unverified|unproven|estimat\w*|approximately|about|"
    r"speculat\w*|might|may|could|would|should|if|whether|supposedly|seems?)\b|n't\b"
)
# Remove limited provenance and location adjuncts, never a generic unknown prefix.
ATTRIBUTION = (
    r"(?:the |a |an |another )?(?:(?:official|local|museum|archive|first|second|field|"
    r"survey|town|public|historical|project|library|later|independent|other) )*"
    r"(?:record|archive|catalogue|catalog|register|report|guide|ledger|"
    r"notes?|index|survey|entry|map|log|source|plaque|card|file)s?"
)
LEAD = re.compile(
    rf"^(?:(?:according to|in|per|as recorded in) {ATTRIBUTION}[,:] |"
    rf"{ATTRIBUTION} (?:says?|states?|records?|reports?|notes?|confirms?)(?: that)?[,:]? |"
    rf"{ATTRIBUTION}: |in [0-9]{{4}},? )"
)


@dataclass(frozen=True)
class Query:
    target: str
    role: Role | None
    dimension: str = ""


def entity(text: str) -> str:
    return text.removeprefix("the ").strip()


def parse_question(question: str) -> Query | None:
    q = canonical(question).removesuffix("?")
    if DENY.search(q):
        return None
    for role in ROLES:
        verbs = rf"who (?:{role.active})"
        title = rf"who (?:is|was) (?:the )?(?:{role.agent}) (?:of|for)"
        product = (
            rf"who (?:drew|provided|created) (?:the )?(?:{role.product}) (?:for|of)"
        )
        for cue in (verbs, title, product) if role.product else (verbs, title):
            if m := re.fullmatch(rf"(?:{cue}) (.+)", q):
                return Query(entity(m[1]), role)
    if m := re.fullmatch(r"how (\w+) (?:is|was) (.+)", q):
        if m[1] in DIMENSIONS:
            return Query(entity(m[2]), None, DIMENSIONS[m[1]])
    if m := re.fullmatch(r"what (?:is|was) the (depth|height|length|width) of (.+)", q):
        return Query(entity(m[2]), None, m[1])
    return None


def clauses(text: str):
    # Preserve decimal points and question marks. Never combine fragments.
    for sentence in re.split(r"(?<=[.!?])\s+|[;\n]", text):
        if not sentence.strip() or "?" in sentence:
            continue
        for part in re.split(
            r"(?:,\s+and|,?\s+(?:but|whereas|while|however,?))\s+", sentence, flags=re.I
        ):
            s = canonical(part).rstrip(".!").strip()
            # Time and bibliographic adjuncts can follow either argument.
            s = re.sub(r",? (?:in|during) (?:the year )?[0-9]{4}$", "", s)
            if s:
                yield LEAD.sub("", s)


def roles(s: str, q: Query, role: Role):
    """Read the agent slot from a verbal or nominal predicate about the target."""
    obj = rf"(?:the )?{re.escape(q.target)}"
    noun = rf"(?:the )?(?:(?:sole|credited|official|original) )?(?:{role.agent})"
    label = rf"(?:{noun} (?:of|for) {obj}|{obj}'s {noun})"
    copula = r"(?:is|was|:|=|–|—)"
    # The slot boundary is independent of the proposed answer.
    active = rf"(?:{role.active})"
    passive = rf"(?:{role.passive})"
    if role.product:
        work = rf"(?:the )?(?:{role.product})"
        draw = "provided|created|produced|contributed"
        drawn = "provided|created|produced|contributed"
        if role == ILLUSTRATION:
            draw += "|drew|painted|made|supplied"
            drawn += "|drawn|painted|made|supplied"
        active = rf"(?:{active}|(?:{draw}) {work} (?:for|of))"
        if m := re.fullmatch(
            rf"(.+?) (?:is|was) credited (?:with|for) (?:{work} (?:for|of)|{role.base.rstrip('e')}ing) {obj}",
            s,
        ):
            yield m[1]
        if m := re.fullmatch(
            rf"(.+?) (?:receives|received) credit for {work} (?:for|of) {obj}", s
        ):
            yield m[1]
        item = rf"(?:{work} (?:for|of|in) {obj}|{obj}'s {work})"
        if m := re.fullmatch(
            rf"{item} (?:(?:is|was|were|are) )?(?:(?:{drawn}) )?by (.+)", s
        ):
            yield m[1]
        if m := re.fullmatch(
            rf"{obj} (?:features|contains|includes|has|with) {work} by (.+)", s
        ):
            yield m[1]
    if m := re.fullmatch(rf"(.+?) {active} {obj}", s):
        yield m[1]
    if m := re.fullmatch(rf"{obj} (?:is |was |has been )?{passive} by (.+)", s):
        yield m[1]
    if m := re.fullmatch(rf"{label}(?: {copula}|:) (.+)", s):
        yield m[1]
    if m := re.fullmatch(
        rf"(.+?) (?:is|was|served as|is credited as|was credited as) {label}", s
    ):
        yield m[1]
    if m := re.fullmatch(rf"{obj} (?:credits|lists|names) (.+?) as {noun}", s):
        yield m[1]


def measures(s: str, q: Query):
    """Normalize direction and extract quantity plus unit, including the decimal."""
    obj = rf"(?:the )?{re.escape(q.target)}"
    attr = q.dimension
    adjective = "|".join(k for k, v in DIMENSIONS.items() if v == attr)
    label = rf"(?:the {attr} of {obj}|{obj}'s {attr})"
    link = r"(?:is|was|measures|measured|reaches|equals|stands at|is recorded as|was recorded as|is listed as|is given as)"
    if m := re.fullmatch(
        rf"{obj} (?:has|had) (?:a )?(?:recorded|measured) {attr} of ({MEASURE})", s
    ):
        yield m[1]
    if m := re.fullmatch(
        rf"{ATTRIBUTION} (?:gives?|lists?|records?) {label} as ({MEASURE})", s
    ):
        yield m[1]
    if q.dimension == "depth":
        vertical = r"(?:from (?:the )?(?:surface|top) to (?:the )?bottom|top to bottom)"
        if m := re.fullmatch(rf"{vertical},? {obj} {link} ({MEASURE})", s):
            yield m[1]
        if m := re.fullmatch(rf"{obj} {link} ({MEASURE}) {vertical}", s):
            yield m[1]
    if m := re.fullmatch(rf"{obj} {link} ({MEASURE}) (?:{adjective}|in {attr})", s):
        yield m[1]
    if m := re.fullmatch(rf"{label}(?: {link}|:) ({MEASURE})", s):
        yield m[1]
    if m := re.fullmatch(
        rf"{obj} (?:has|had|reaches) (?:a |an )?{attr} of ({MEASURE})", s
    ):
        yield m[1]
    if m := re.fullmatch(rf"({MEASURE}) (?:is|was) {label}", s):
        yield m[1]


def equivalent(a: str, b: str) -> bool:
    if re.fullmatch(MEASURE, a) and re.fullmatch(MEASURE, b):
        n, u = a.split()
        k, v = b.split()
        return Decimal(n) == Decimal(k) and u.replace("meter", "metre") == v.replace(
            "meter", "metre"
        )
    return a == b


def denied_statement(s: str, q: Query) -> str:
    """Remove explicit negators for a veto check only, preserving argument order."""
    s = re.sub(r"^(?:it is (?:false|incorrect) that |(?:false|incorrect): )", "", s)
    if q.role:
        positive = q.role.active.split("|")[0]
        s = re.sub(
            rf"\b(?:(?:did|does) not|didn't|doesn't) {q.role.base}\b", positive, s
        )
    return re.sub(r"\b(?:not|never) ", "", s).replace("n't ", " ")


def inspect(text: str, q: Query, value: str) -> tuple[bool, bool]:
    """Return explicit support and veto independently, including within one source."""
    supported = False
    veto = False
    for s in clauses(text):
        if q.target not in s:
            continue
        negative = bool(DENY.search(s))
        if negative:
            # Uncertain claims cannot support, and explicit denials can veto
            # only the corresponding relation, target and typed value.
            stripped = denied_statement(s, q)
            if stripped == s:
                continue
            s = stripped
        slots = roles(s, q, q.role) if q.role else measures(s, q)
        for slot in slots:
            if negative:
                veto |= equivalent(slot, value)
            elif slot == value:
                supported = True
            elif not equivalent(slot, value):
                veto = True
    return supported, veto


def clause(req: Input) -> bool:
    """Evaluate only a valid, already bound proposal. Other sources can veto only."""
    if type(req.cite) is not int or not 0 <= req.cite < len(req.texts):
        return False
    q = parse_question(req.question)
    if not q or not re.fullmatch(r"[\w][\w' -]*", q.target):
        return False
    text = req.texts[req.cite]
    if not literal(req.value, text):
        return False
    value = canonical(req.value)
    if q.role:
        if not re.fullmatch(rf"{PERSON}(?: {PERSON}){{0,3}}", req.value):
            return False
    elif not re.fullmatch(MEASURE, value):
        return False
    supported, veto = inspect(text, q, value)
    return (
        supported
        and not veto
        and not any(
            inspect(row, q, value)[1]
            for i, row in enumerate(req.texts)
            if i != req.cite
        )
    )
