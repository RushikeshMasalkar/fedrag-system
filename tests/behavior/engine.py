"""Single-use coordinator. Durable reservations precede loopback dispatch."""

import json
import time

import citation_first_cases as frozen
import httpx

from fedrag.track_a import arch_b

from . import predict, receipt
from .design import BEACON, LIMITS, MODEL, Stop, digest, encode, plan, require
from .report import recount


class Experiment:
    def __init__(
        self, path, session, start, *, scripted=False, clock=time.monotonic
    ) -> None:
        self.path, self.start, self.clock = path, start, clock
        self.config = plan()
        self.run = receipt.initial("scripted" if scripted else "synthetic", session)
        self.rows: list[dict] = []
        self.resources: dict = {}
        self.last_ids: list[int] = []
        self.api: httpx.Client
        self.stage = "resource"
        self.path.touch(exist_ok=False)
        self.previous = digest(b"")
        self.save()

    def elapsed(self):
        return self.clock() - self.start

    def guard(self):
        require(self.run["stop"] == "active", "session")
        require(0 <= self.elapsed() < 3480, "deadline")

    def save(self):
        ms = max(0, min(int(self.elapsed() * 1000), 3600000))
        r = self.run
        if r["phase"] != "complete":
            r["times"][r["phase"]] += ms - r["elapsed_ms"]
            r["elapsed_ms"] = ms
        for k in receipt.RESOURCES:
            r["resources"][k] = self.resources.get(k)
        require(self.path.is_file() and digest(self.path.read_bytes()) == self.previous)
        receipt.save(self.path, self.run, self.rows, self.config)
        self.previous = digest(self.path.read_bytes())

    def stop(self, reason):
        if self.run["stop"] == "active":
            self.run["stop"] = reason if reason in receipt.STOPS[2:] else "integrity"
            self.save()

    def attach(self, api):
        require(self.run["phase"] == "setup" and not hasattr(self, "api"), "session")
        require(
            isinstance(api._transport, httpx.MockTransport)
            == (self.run["mode"] == "scripted"),
            "identity",
        )
        self.api = api
        self.base_url = api.base_url

    def grammar(self, arm, n):
        if self.run["mode"] == "scripted":
            return digest(f"mock-{arm}-{n}".encode())
        return self.config["grammars"][(n - 1) * 2 + arm]

    def aux(self, path, body):
        self.guard()
        require(
            self.run["phase"] in ("admission", "study")
            and path in ("apply-template", "tokenize")
        )
        key = "template" if path == "apply-template" else "tokenizer"
        require(self.run[key] < 164, "budget")
        self.run[key] += 1
        self.save()
        res = self.api.post(self.base_url.copy_with(path="/" + path), json=body)
        res.raise_for_status()
        data = res.json()
        if path == "tokenize":
            self.last_ids = data["tokens"]
            require(
                self.last_ids and all(type(t) is int for t in self.last_ids), "tokens"
            )
        return data

    def request(self, method, path, **kwargs):
        # The frozen generation and fit helpers call this narrow HTTPX facade.
        if (method, path) == ("GET", "models"):
            self.guard()
            return self.api.get(path, **kwargs)
        require(method == "POST")
        if path == "chat/completions":
            require(self.run["phase"] == "preflight", "schedule")
            data, _ = self.generate(kwargs["json"], None)
        else:
            data = self.aux(path.rsplit("/", 1)[1], kwargs["json"])
        return httpx.Response(
            200, json=data, request=httpx.Request(method, self.base_url)
        )

    def checked(self):
        require(self.run["completed"] == self.run["checked"] + 1)
        self.run["checked"] += 1
        self.save()

    def generate(self, body, arm):
        self.guard()
        r = self.run
        phase = r["phase"]
        j = r["reserved"]
        require(
            phase in LIMITS
            and j < {"preflight": 6, "admission": 8, "study": 88}[phase],
            "budget",
        )
        require(r["checked"] == r["completed"] == j, "schedule")
        if phase != "preflight":
            expected = (
                j - 6 if j < 8 else self.config["schedule"][(j - 8) // 2] ^ (j % 2)
            )
            require(arm == expected, "schedule")
            schema = body["response_format"]["json_schema"]["schema"]
            idx = 0 if phase == "admission" else 4
            require(
                digest(encode(schema, ordered=True))
                == self.config["ordered_by_prefix"][arm][idx],
                "parity",
            )
        req = self.api.build_request("POST", "chat/completions", json=body)
        require(
            req.content == encode(body, ordered=True)
            or json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode()
            == req.content,
            "parity",
        )
        r["reserved"] += 1
        self.save()
        self.guard()
        start = self.clock()
        try:
            response = self.api.send(req)
            elapsed = int((self.clock() - start) * 1e6)
            response.raise_for_status()
            data = json.loads(response.content, object_pairs_hook=arch_b._unique_pairs)
        except Exception:
            raise Stop("transport") from None
        r["completed"] += 1
        self.save()
        self.guard()
        require(data.get("model") == MODEL, "identity")
        if r["mode"] == "synthetic":
            fingerprint = data.get("system_fingerprint", "")
            prefix = self.config["release"] + "-"
            require(
                fingerprint.startswith(prefix)
                and len(fingerprint) >= len(prefix) + 7
                and self.config["llama"].startswith(fingerprint[len(prefix) :]),
                "identity",
            )
        return data, elapsed

    def study(self):
        schedule = [(c.inputs(), int(not c.control_first)) for c in frozen.cases()]
        for i, (inputs, first) in enumerate(schedule):
            pair = predict.pair(self, inputs, first)
            case = frozen.cases()[i]
            scored = []
            for j, (arm, decoded, obs) in enumerate(pair):
                row = dict(
                    scenario=i,
                    seq=9 + 2 * i + j,
                    arm=arm,
                    schema=self.config["ordered_by_prefix"][arm][4],
                    **obs,
                    **frozen.score(case, decoded),
                )
                checks = recount(row, case)
                require(all(row[k] is v for k, v in checks.items() if k in row))
                row.update(checks)
                row["seal"] = receipt.seal(row, self.run)
                scored.append(row)
            self.rows.extend(scored)
            self.save()

    def advance(self, phase, approved):
        try:
            self.guard()
            require(approved is True, "approval")
            require(
                phase in LIMITS
                and self.run["phase"]
                == receipt.PHASES[receipt.PHASES.index(phase) - 1],
                "schedule",
            )
            self.save()
            self.run["phase"] = phase
            self.stage = phase if phase != "study" else "integrity"
            if phase == "preflight":
                predict.preflight(self)
            elif phase == "admission":
                predict.pair(self, BEACON, 0)
            else:
                self.study()
            require(
                self.run["checked"]
                == {"preflight": 6, "admission": 8, "study": 88}[phase],
                "schedule",
            )
            self.guard()
            self.save()
            if phase == "study":
                self.run["phase"] = "shutdown"
                self.save()
        except BaseException as exc:
            self.stop(
                str(exc)
                if isinstance(exc, Stop)
                else "transport"
                if isinstance(exc, httpx.HTTPError)
                else self.stage
            )
            raise Stop(self.run["stop"]) from None

    def finish(self):
        require(
            self.run["phase"] == "shutdown" and self.run["stop"] == "active", "schedule"
        )
        require(self.elapsed() < 3540, "deadline")
        self.save()
        require(plan() == self.config, "identity")
        self.run.update(phase="complete", stop="finished")
        self.save()
        return receipt.verify(self.path)
