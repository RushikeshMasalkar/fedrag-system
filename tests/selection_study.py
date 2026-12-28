"""Reproduce the frozen synthetic comparison without any generation endpoint."""

import argparse
import json
import re
import uuid
from collections import Counter
from dataclasses import dataclass

import httpx
from eligibility_order import eligible, identifiers, order
from selection_fixtures import FAMILIES, Pair, suite

from fedrag import grounding
from fedrag.track_a import arch_b


class LocalRows:
    """A private resolver per invented list. Handles never enter selection."""

    def __init__(self, texts):
        self.rows = [
            dict(handle=uuid.uuid4().hex, text=text, doc=i, idx=0, model="mock")
            for i, text in enumerate(texts)
        ]
        self.lookup = {r["handle"]: r for r in self.rows}

    def resolve(self, handle):
        return self.lookup.get(handle)


@dataclass(frozen=True)
class Prefix:
    indices: tuple[int, ...]
    tokens: int


def pack(question, store, positions):
    counts = []

    def respond(req):
        body = json.loads(req.content)
        if req.url.path == "/apply-template":
            prompt = "\n".join(
                x for m in body["messages"] for x in (m["role"], m["content"])
            )
            return httpx.Response(200, json={"prompt": prompt})
        assert req.url.path == "/tokenize"
        counts.append(len(re.findall(r"\w+|[^\w\s]", body["content"])))
        return httpx.Response(200, json={"tokens": [0] * counts[-1]})

    selected = positions[:5]
    shown = arch_b.display(store, [store.rows[i] for i in selected])
    with httpx.Client(
        transport=httpx.MockTransport(respond), base_url="http://127.0.0.1/v1"
    ) as api:
        fitted, tokens = grounding.fit(api, arch_b.PROMPT, question, shown, 256)
    assert fitted == shown[: len(fitted)] and tokens <= 1760
    assert all(count > 1760 for count in counts[:-1])
    return Prefix(selected, counts[0]), Prefix(selected[: len(fitted)], tokens)


def compare(question, texts):
    store = LocalRows(texts)
    return (
        pack(question, store, tuple(range(len(texts)))),
        pack(question, store, order(question, texts)),
    )


@dataclass(frozen=True)
class View:
    prefix: Prefix
    useful: set[int]
    lexical: set[int]
    pages: set[str]
    decoys: set[int]
    wrong: set[int]
    protected: set[int]
    repeats: int

    @property
    def joint(self):
        return self.useful & self.lexical

    def rank(self, i):
        rows = self.prefix.indices
        return rows.index(i) + 1 if i in rows else 6

    @property
    def first(self):
        return min(map(self.rank, self.useful), default=6)


def score(pair: Pair, rows, prefix: Prefix) -> View:
    indices = prefix.indices
    useful = {i for i in indices if rows[i].fact == pair.truth}
    return View(
        prefix,
        useful,
        {i for i in indices if eligible(pair.query, rows[i].text)},
        {rows[i].page for i in useful},
        {i for i in indices if rows[i].decoy},
        {
            i
            for i in indices
            if (fact := rows[i].fact) and fact.relation != pair.truth.relation
        },
        {i for i in indices if rows[i].protected},
        len(indices) - len({rows[i].page for i in indices}),
    )


def evaluate(pair):
    # Finish both arms for both owners before accessing any annotation.
    runs = [compare(pair.query, tuple(r.text for r in rows)) for rows in pair.owners]
    return tuple(
        tuple(
            tuple(score(pair, pair.owners[s], runs[s][a][stage]) for s in range(2))
            for a in range(2)
        )
        for stage in range(2)
    )


def transition(c, t):
    return ("keep" if t else "loss") if c else ("gain" if t else "neither")


def changes(c, t):
    d: Counter[str] = Counter()
    for attr in ("useful", "lexical", "joint"):
        d[attr + "_" + transition(getattr(c, attr), getattr(t, attr))] += 1
    d["enter"] = len(t.useful - c.useful)
    d["exit"] = len(c.useful - t.useful)
    d["page_loss"] = len(c.pages - t.pages)
    d["later"] = int(c.first < t.first < 6)
    d["trap"] = int(
        not c.lexical and bool(t.lexical) and bool(c.useful) and not t.useful
    )
    d["repeat_up"] = int(t.repeats > c.repeats)
    d["shorter"] = int(len(t.prefix.indices) < len(c.prefix.indices))
    d["longer"] = int(len(t.prefix.indices) > len(c.prefix.indices))
    d["cost_up"] = int(t.prefix.tokens > c.prefix.tokens)
    d["cost_down"] = int(t.prefix.tokens < c.prefix.tokens)
    for attr in ("decoys", "wrong", "protected"):
        old, new = getattr(c, attr), getattr(t, attr)
        d[attr + "_new"] = len(new - old)
        d[attr + "_up"] = sum(t.rank(i) < c.rank(i) for i in new & old)
    return d


def summarize(pair, stages, stage):
    control, treatment = stages[stage]
    totals: Counter[str] = Counter()
    for name, arm, pre in zip(("c", "t"), stages[stage], stages[0], strict=True):
        for v, initial in zip(arm, pre, strict=True):
            for attr in (
                "useful",
                "lexical",
                "joint",
                "pages",
                "decoys",
                "wrong",
                "protected",
            ):
                totals[name + attr] += len(getattr(v, attr))
            totals[name + "repeats"] += v.repeats
            totals[name + "rank" + str(v.first)] += 1
            totals[name + "size" + str(len(v.prefix.indices))] += 1
            totals[name + "slots"] += len(v.prefix.indices)
            totals[name + "tokens"] += v.prefix.tokens
            totals[name + "trim"] += len(initial.useful - v.useful)
            totals[name + "trim_joint"] += len(initial.joint - v.joint)
        totals[name + "distinct"] += len(arm[0].pages | arm[1].pages)
    for c, t in zip(control, treatment, strict=True):
        totals.update(changes(c, t))
    for attr in ("useful", "lexical", "joint"):
        a, b = (all(getattr(v, attr) for v in arm) for arm in stages[stage])
        totals["pair_" + attr + "_" + transition(a, b)] += 1
    totals["pair_trap"] = int(
        totals["pair_lexical_gain"] and totals["pair_useful_loss"]
    )
    if identifiers(pair.query):
        for name, arm in zip(("c", "t"), stages[stage], strict=True):
            totals[name + "ids"] += sum(bool(v.lexical) for v in arm)
            totals[name + "paired_ids"] += all(v.lexical for v in arm)
    return totals


def sequence(counts, keys):
    return "/".join(str(counts[k]) for k in keys.split())


def table(results, stage):
    groups: dict[str, Counter[str]] = {"All": Counter()}
    for pair, stages in results:
        values = summarize(pair, stages, stage)
        family = f"{pair.family:02} {FAMILIES[pair.family - 1]}"
        for key in ("All", f"Seed {pair.seed}", family, f"{family} · {pair.seed}"):
            groups.setdefault(key, Counter()).update(values)
    yield "| Group | Joint pairs | Semantic pairs | Lexical pairs | Useful +/− | Fit loss C/T | Decoy new/up | Wrong new/up | Trap |"
    yield "|---|---|---|---|---|---|---|---|---|"
    for label in sorted(
        groups, key=lambda x: (x != "All", not x.startswith("Seed"), x)
    ):
        d = groups[label]
        columns = [
            sequence(
                d,
                " ".join(
                    f"pair_{attr}_{k}" for k in ("keep", "loss", "gain", "neither")
                ),
            )
            for attr in ("joint", "useful", "lexical")
        ]
        columns.extend(
            sequence(d, keys)
            for keys in (
                "enter exit",
                "ctrim ttrim",
                "decoys_new decoys_up",
                "wrong_new wrong_up",
                "pair_trap",
            )
        )
        yield "| " + " | ".join([label, *columns]) + " |"


def report(results):
    yield "# Synthetic paired evidence tables"
    yield ""
    yield "See the [study](TRACK_A_EVIDENCE_SELECTION.md) for definitions and the decision."
    yield "Each pair column lists both succeed / control only / treatment only / neither."
    yield "Useful entries and exits count original local rows. Fit loss counts useful"
    yield "rows trimmed in each arm. Promotions separate new inclusion from earlier"
    yield "position among retained rows. Trap counts pairs gaining lexical availability"
    yield "while losing semantic availability. Family × seed cells contain five cases."
    yield ""
    for stage, title in enumerate(("Before fitting", "After fitting")):
        yield "## " + title
        yield ""
        yield from table(results, stage)
        yield ""


def ledger(results):
    """Every local change, including isolated costs and losses, keyed by invented case."""
    for pair, stages in results:
        for stage, (control, treatment) in enumerate(stages):
            for side, (c, t) in enumerate(zip(control, treatment, strict=True)):
                row = dict(
                    family=pair.family,
                    seed=pair.seed,
                    variant=pair.variant,
                    side=side,
                    fitted=stage,
                )
                row.update(changes(c, t))
                for name, v, pre in zip(("c", "t"), (c, t), stages[0], strict=True):
                    row[name + "_tokens"] = v.prefix.tokens
                    row[name + "_size"] = len(v.prefix.indices)
                    row[name + "_first"] = v.first if v.useful else 0
                    row[name + "_fit_loss"] = len(pre[side].useful - v.useful)
                    row[name + "_pages"] = len(v.pages)
                    row[name + "_repeats"] = v.repeats
                yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ledger", action="store_true")
    mode.add_argument("--totals", action="store_true")
    args = parser.parse_args()
    results = [(pair, evaluate(pair)) for pair in suite()]
    if args.ledger:
        for entry in ledger(results):
            print(json.dumps(entry, sort_keys=True))
    elif args.totals:
        for stage in (0, 1):
            total: Counter[str] = Counter()
            for pair, stages in results:
                total.update(summarize(pair, stages, stage))
            print(json.dumps(total, sort_keys=True))
    else:
        print("\n".join(report(results)), end="")
