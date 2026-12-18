import math
import re
import string
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from .schema import Question, words


def normalize(s: str) -> list[str]:
    s = s.lower().translate(str.maketrans("", "", string.punctuation))
    return re.sub(r"\b(a|an|the)\b", " ", s).split()


def f1(a: list, b: list) -> float:
    hits = sum((Counter(a) & Counter(b)).values())
    return 2 * hits / (len(a) + len(b)) if a or b else 1.0


def retrieval(ids: list, gold: dict) -> dict:
    unique = list(dict.fromkeys(ids))[:10]
    rel = {k for k, v in gold.items() if v > 0}

    def dcg(scores):
        return sum(s / math.log2(i + 2) for i, s in enumerate(scores))

    return dict(
        recall5=len(set(unique[:5]) & rel) / max(1, len(rel)),
        recall10=len(set(unique) & rel) / max(1, len(rel)),
        precision10=len(set(unique) & rel) / 10,
        mrr10=next((1 / i for i, x in enumerate(unique, 1) if x in rel), 0.0),
        ndcg10=dcg([gold.get(x, 0) for x in unique])
        / (dcg(sorted(gold.values(), reverse=True)[:10]) or 1),
    )


def resource_metrics(items: list[str], labels: dict) -> dict:
    # FedWeb resource selection protocol used by FeB4RAG.
    gains = [labels.get(x, 0.0) for x in items]
    ideal = sorted(labels.values(), reverse=True)

    def discounted(v):
        return sum(x / math.log2(i + 2) for i, x in enumerate(v))

    result = {f"nP{k}": sum(gains[:k]) / (sum(ideal[:k]) or 1) for k in (1, 5)}
    for k in (10, 20, 100):
        result[f"ndcg{k}"] = discounted(gains[:k]) / (discounted(ideal[:k]) or 1)
    return result


def qa(q: Question, out: dict, stores: dict) -> dict:
    pred = normalize(out["answer"])
    answers = [normalize(a) for a in q.answers]
    cited = set()
    facts = set()
    faithful = []
    for claim in out["claims"]:
        tokens = set()
        for i, handles in claim["sources"].items():
            for h in handles:
                row = stores[i].resolve(h)
                cited.add(row["doc"])
                tokens.update(words(row["text"]))
                import json

                meta = json.loads(
                    stores[i]
                    .db.execute("SELECT raw FROM docs WHERE id=?", (row["doc"],))
                    .fetchone()[0]
                )["metadata"]
                for j, s in enumerate(meta.get("sentences", [])):
                    if s.strip() and " ".join(s.split()) in row["text"]:
                        facts.add((row["doc"], j))
        values = set(words(claim["value"]))
        faithful.append(len(tokens & values) / max(1, len(values)))
    gold = set(q.gold)
    m = dict(
        em=float(pred in answers),
        token_f1=max(
            (
                f1(pred, a)
                if pred == a
                or not any(x in (["yes"], ["no"], ["noanswer"]) for x in (pred, a))
                else 0.0
                for a in answers
            ),
            default=0.0,
        ),
        abstention=float(out["abstain"]),
        citation_precision=len(cited & gold) / max(1, len(cited)),
        completeness_proxy=len(cited & gold) / max(1, len(gold)),
        faithfulness_lexical=mean(faithful) if faithful else 0.0,
    )
    if q.facts:
        m["support_f1"] = f1(list(facts), q.facts)
    return m


def average(records: list[dict]) -> dict:
    return {
        k: mean(r[k] for r in records if k in r)
        for k in sorted({k for r in records for k in r})
    }


def judgments(path: Path):
    result: dict = defaultdict(dict)
    with path.open() as f:
        for line in f:
            q, _, item, grade = line.split()
            result[q][item] = float(grade)
    return result


def ranked_metrics(ids: list[str], gold: set[str], k: int) -> dict:
    """Binary document judgments, with unjudged pairs excluded from ranking means."""
    unique = list(dict.fromkeys(ids))
    ranks = [i for i, key in enumerate(unique, 1) if key in gold]
    result: dict = dict(
        gold_count=len(gold),
        retrieved=len(unique),
        empty=not ids,
        available=bool(gold),
        selected_hits=sum(i <= k for i in ranks),
    )
    result.update(
        hit=bool(result["selected_hits"]) if gold else None,
        precision=result["selected_hits"] / k if gold else None,
        mrr=(1 / ranks[0] if ranks else 0.0) if gold else None,
    )
    for depth in (1, 3, 5):
        hits = sum(i <= depth for i in ranks)
        result[f"hits{depth}"] = hits
        result[f"recall{depth}"] = hits / len(gold) if gold else None
    for depth in {k, 5}:
        ideal = sum(1 / math.log2(i + 1) for i in range(1, min(depth, len(gold)) + 1))
        score = sum(1 / math.log2(i + 1) for i in ranks if i <= depth)
        result["ndcg" if depth == k else "ndcg5"] = score / ideal if ideal else None
    if k == 5:
        result["ndcg5"] = result["ndcg"]
    return result


def score_answer(text: str, aliases: list[str]) -> dict:
    """Abstention and unanswerable questions have separate denominators."""
    predicted = normalize(text)
    gold = [normalize(alias) for alias in aliases]
    return dict(
        answerable=bool(gold),
        answered=bool(text),
        em=predicted in gold if gold else None,
        f1=max((f1(predicted, a) for a in gold), default=None),
        selective_correct=bool(gold) and predicted in gold if text else None,
    )
