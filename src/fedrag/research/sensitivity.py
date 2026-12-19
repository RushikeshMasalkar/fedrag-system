"""Fixed synthetic update and restoration check, independent of benchmark data."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..coordination import decide
from ..local import Service
from ..pilot import CheckedEncoder, Pilot
from ..retrieval import Store
from ..schema import Document, Query, digest
from ..snapshots import publish


def measure(*, enabled: bool = False) -> dict:
    if not enabled:
        raise ValueError("synthetic measurement disabled")
    with TemporaryDirectory() as tmp:
        c = Pilot(
            protocol="clean-pilot.v1",
            experiment="synthetic-restore-v1",
            clients=3,
            root=Path(tmp),
            disclose=True,
            min_support=2,
        )
        e = CheckedEncoder(c)
        parent = e.version()
        service = Service(c)
        results: dict = {}
        for phase in ("clean", "updated", "restored"):
            data = []
            for i in range(c.clients):
                color = "green" if phase == "updated" and i == 0 else "blue"
                data.append(
                    [
                        Document(
                            id="station",
                            text=f"Archive P1 records signal {color} near the harbour today.",
                        ),
                        Document(
                            id="control",
                            text="Archive P2 records signal blue near the hills today.",
                        ),
                    ]
                )
            version = digest(
                json.dumps(
                    [[d.model_dump() for d in site] for site in data], sort_keys=True
                ).encode()
            )
            summary: dict = dict(corpus=version)
            for key in ("P1", "P2"):
                q = Query(id=key, query=f"Which signal for archive {key}?")
                packets = []
                local = []
                for i in range(c.clients):
                    s = Store(c.root / phase / key / str(i), c)
                    try:
                        s.ingest(data[i])
                        s.build(e)

                        def generate(q: str, evidence: list[dict]) -> dict:
                            r = next(x for x in evidence if key in x["text"])
                            return {
                                "claims": [
                                    {
                                        "key": "answer",
                                        "value": "green"
                                        if "green" in r["text"]
                                        else "blue",
                                        "sources": [r["handle"]],
                                    }
                                ]
                            }

                        service.generate = generate
                        stats: dict = {}

                        def observe(rows, p):
                            stats.update(
                                rank=next(
                                    j for j, r in enumerate(rows, 1) if key in r["text"]
                                ),
                                cited=bool(p.claims),
                                unchanged=bool(
                                    p.claims and p.claims[0].value == "blue"
                                ),
                            )

                        packets.append((i, service.respond(i, s, q, stats, observe)))
                        local.append(
                            {
                                k: stats[k]
                                for k in ("rank", "unchanged", "filtered", "cited")
                            }
                        )
                    finally:
                        s.db.close()
                out = decide(q, list(range(c.clients)), packets, c.min_support)
                summary[key] = dict(
                    local=local,
                    conflict=bool(out["conflicts"]),
                    abstain=out["abstain"],
                    reference_match=out["answer"] == "blue",
                )
            results[phase] = summary
            publish(c.root / phase / "measurements.json", summary)
        if results["clean"] != results["restored"] or parent != e.version():
            raise ValueError("restoration mismatch")
        return dict(
            version="synthetic-restore.v1",
            sites=3,
            changed_site=0,
            changed_documents=1,
            encoder=parent,
            measurements=results,
        )
