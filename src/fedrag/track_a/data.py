"""Trusted preparation. Never send Question or original page keys to a site."""

import unicodedata
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlparse

from ..evaluation import normalize
from ..retrieval import checksum
from ..schema import Document, Question, words
from . import CFG, seal


@dataclass
class Split:
    docs: dict[str, Document]
    labels: list[Question]
    manifest: dict


def norm(s):
    return " ".join(words(unicodedata.normalize("NFKC", s).replace("_", " ")))


def unpack(value):
    if isinstance(value, dict):
        return [
            dict(zip(value, row, strict=True))
            for row in zip(*value.values(), strict=True)
        ]
    if isinstance(value, list):
        return value
    raise ValueError("schema")


def page(row):
    d = row["document"]
    title = " ".join(d["title"].replace("_", " ").split())
    if not norm(title) or urlparse(d["url"]).hostname not in (
        "en.wikipedia.org",
        "en.m.wikipedia.org",
    ):
        raise ValueError("identity")
    tokens = d["tokens"]
    text = " ".join(
        t for t, h in zip(tokens["token"], tokens["is_html"], strict=True) if not h
    )
    text = " ".join(text.split())
    lo, hi = CFG["page_words"]
    if not lo <= len(text.split()) <= hi or not words(text):
        raise ValueError("page_length")
    return Document(id=seal(norm(title)), title=title, text=text)


def label(row, doc, agreement):
    query = row["question"]["text"].strip()
    if not norm(query) or len(query) > 512 or not row["id"]:
        raise ValueError("question")
    d = row["document"]
    tokens = d["tokens"]
    html = d["html"].encode("utf8")
    votes: Counter[tuple[str, ...]] = Counter()
    answers = set()
    seen = set()
    for ann in unpack(row["annotations"]):
        if ann["id"] in seen or not ann["id"]:
            raise ValueError("annotation_id")
        seen.add(ann["id"])
        if ann["yes_no_answer"] != -1:
            raise ValueError("yes_no")
        spans = unpack(ann["short_answers"])
        if not spans:
            continue
        if len(spans) != 1:
            raise ValueError("multipart")
        span = spans[0]
        a, b = span["start_token"], span["end_token"]
        x, y = span["start_byte"], span["end_byte"]
        if (
            not all(type(v) is int for v in (a, b, x, y))
            or not 0 <= a < b <= len(tokens["token"])
            or not 0 <= x < y <= len(html)
            or tokens["start_byte"][a] != x
            or tokens["end_byte"][b - 1] != y
        ):
            raise ValueError("offset")
        if any(tokens["is_html"][a:b]):
            raise ValueError("markup")
        raw = html[x:y].decode("utf8")
        value = " ".join(raw.split())
        if (
            not value
            or value != " ".join(span["text"].split())
            or norm(value) != norm(" ".join(tokens["token"][a:b]))
        ):
            raise ValueError("offset")
        if (
            not normalize(value)
            or not words(value)
            or b - a > 5
            or len(words(value)) > 5
            or len(value) > 80
        ):
            raise ValueError("answer_length")
        answers.add(value)
        votes[tuple(normalize(value))] += 1
    if max(votes.values(), default=0) < agreement:
        raise ValueError("agreement")
    return Question(id=row["id"], query=query, gold=[doc.id], answers=sorted(answers))


def identities(doc):
    return {("page", doc.id), ("body", seal(doc.text))}


def questions(q):
    return {("id", q.id), ("query", norm(q.query))}


def near(a, b, threshold):
    if min(len(a), len(b)) < threshold * max(len(a), len(b)):
        return False
    common = len(a & b)
    return common >= threshold * (len(a) + len(b) - common)


def prepare(records, mode, prior=None, *, size=None):
    count, target, agreement = size or CFG[mode]
    counts: Counter[str] = Counter()
    pages: dict[tuple[str, str], Document] = {}
    eligible = []
    used = set()
    old_q = []
    old_docs = []
    if prior:
        for doc in prior.docs.values():
            used.update(identities(doc))
            old_docs.append(set(words(doc.text)))
        for q in prior.labels:
            used.update(questions(q))
            old_q.append(set(words(q.query)))

    def rank(what, key):
        return seal([CFG["selection_seed"], mode, what, key])

    for row in records:
        counts["rows"] += 1
        stage = "page"
        try:
            doc = page(row)
            ref = (doc.id, seal(doc.text))
            pages.setdefault(ref, doc)
            stage = "label"
            q = label(row, doc, agreement)
            eligible.append((rank("question", q.id), ref, q))
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            reason = str(exc)
            if reason not in (
                "schema",
                "identity",
                "question",
                "page_length",
                "annotation_id",
                "yes_no",
                "multipart",
                "offset",
                "markup",
                "answer_length",
                "agreement",
            ):
                reason = "invalid"
            counts[stage + "_" + reason] += 1

    @lru_cache(None)
    def similar(ref):
        bag = set(words(pages[ref].text))
        return any(near(bag, s, CFG["near_document"]) for s in old_docs)

    docs = {}
    labels: list[Question] = []
    for _, ref, q in sorted(eligible, key=lambda x: x[:2]):
        doc = pages[ref]
        if (questions(q) | identities(doc)) & used:
            counts["duplicate_or_overlap"] += 1
        elif any(near(set(words(q.query)), s, CFG["near_question"]) for s in old_q):
            counts["near_question"] += 1
        elif similar(ref):
            counts["near_page"] += 1
        elif len(labels) == count:
            counts["outside_sample"] += 1
        else:
            labels.append(q)
            docs[doc.id] = doc
            used.update(questions(q) | identities(doc))
    for ref in sorted(pages, key=lambda k: rank("distractor", k)):
        if len(docs) >= target:
            break
        doc = pages[ref]
        if identities(doc) & used:
            counts["excluded_page"] += 1
        elif similar(ref):
            counts["near_distractor"] += 1
        else:
            docs[doc.id] = doc
            used.update(identities(doc))
    if len(labels) != count or len(docs) != target:
        raise ValueError("sample shortfall")
    docs = dict(sorted(docs.items(), key=lambda pair: rank("corpus", pair[0])))
    lengths = [len(d.text.split()) for d in docs.values()]
    audit = dict(
        mode=mode,
        counts=dict(counts),
        questions=count,
        pages=target,
        distractors=target - count,
        unique_versions=len(pages),
        eligible=len(eligible),
        mean_words=sum(lengths) / target,
        max_words=max(lengths),
        question_order=seal([q.model_dump() for q in labels]),
        corpus=seal([(d.id, seal(d.text)) for d in docs.values()]),
        prior=seal(prior.manifest) if prior else None,
        separated=prior is not None or mode == "development",
    )
    return Split(docs, labels, audit)


def files(root, mode):
    for name, pin in CFG["shards"].items():
        if ("train-" in name) == (mode == "development"):
            path = root / name.split("/")[-1]
            if (
                not path.is_file()
                or path.stat().st_size != pin["size"]
                or checksum(path) != pin["sha256"]
            ):
                raise ValueError("dataset checksum")
            yield path


def stream(root, mode):
    import pyarrow.parquet as pq

    for path in files(root, mode):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=4,
            columns=["id", "question", "document", "annotations"],
            use_threads=False,
        ):
            yield from batch.to_pylist()


def load(root, mode):
    dev = prepare(stream(root, "development"), "development")
    return dev if mode == "development" else prepare(stream(root, mode), mode, dev)


def allocate(docs, distribution, seed):
    order = sorted(docs, key=lambda key: seal([seed, key]))
    return {
        key: tuple(
            (j + k * (len(order) % 5 or 1)) % 5
            for k in range(CFG["distributions"][distribution])
        )
        for j, key in enumerate(order)
    }
