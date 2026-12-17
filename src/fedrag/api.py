import json
import os
import ssl
import threading

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .aggregation import aggregate, route
from .experiment import execute, worker
from .generation import Silo, generator, reranker
from .retrieval import Store
from .schema import Document, Packet, Query, Settings


def settings():
    return Settings.load(os.getenv("FED_CONFIG", "configs/demo.yaml"))


def app():
    service = FastAPI()

    @service.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        return JSONResponse({"error": "invalid input"}, 422)

    @service.middleware("http")
    async def sanitize(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:
            return JSONResponse({"error": "operation failed"}, 500)

    @service.get("/health")
    def health():
        return {"ok": True}

    return service


admin = app()
silo = app()
coordinator = app()
simulation = app()
lock = threading.Lock()


def index():
    return int(os.environ["FED_CLIENT"])


@admin.post("/ingest")
def ingest(docs: list[Document]):
    with lock:
        c = settings()
        s = Store(c.root / str(index()), c)
        s.ingest(docs)
        s.db.close()
        return {"count": len(docs)}


@admin.post("/build")
def build():
    with lock:
        s = worker(settings(), index(), True)
        s.db.close()
        return {"index": s.active}


def local(c: Settings, i: int, q: Query, generate, rank):
    s = worker(c, i)
    try:
        return Silo(i, s, generate, rank).ask(q)
    finally:
        s.db.close()


@silo.post("/query", response_model=Packet)
def respond(q: Query):
    with lock:
        c = settings()
        return local(c, index(), q, generator(c), reranker(c) if c.rerank else None)


def ask(c: Settings, q: Query, selected=None):
    generate = generator(c)
    rank = reranker(c) if c.rerank else None
    ids = list(range(c.clients)) if selected is None else selected
    packets = [local(c, i, q, generate, rank) for i in ids]
    return aggregate(
        q, packets, c.min_support, generator(c, True) if c.synthesis else None
    )


@simulation.post("/query")
def simulated(q: Query):
    with lock:
        return ask(settings(), q)


@coordinator.get("/clients")
def clients():
    return list(range(len(json.loads(os.environ["FED_URLS"]))))


@coordinator.post("/query")
def query(q: Query, selected: list[int] | None = None):
    c = settings()
    tls = ssl.create_default_context(cafile=os.environ["FED_CA"])
    tls.load_cert_chain(os.environ["FED_CERT"], os.environ["FED_KEY"])
    urls = json.loads(os.environ["FED_URLS"])

    def endpoint(url: str):
        if httpx.URL(url).scheme != "https":
            raise ValueError("TLS required")

        def invoke(q: Query):
            with httpx.Client(verify=tls, trust_env=False, timeout=300) as session:
                return Packet.model_validate_json(
                    session.post(url + "/query", json=q.model_dump())
                    .raise_for_status()
                    .content
                )

        return invoke

    packets = route(
        q,
        {i: endpoint(u) for i, u in enumerate(urls)},
        clients() if selected is None else selected,
    )
    return aggregate(
        q, packets, c.min_support, generator(c, True) if c.synthesis else None
    )


state: dict = {"status": "idle"}


@admin.get("/sources/{handle}")
def check_reference(handle: str):
    # Resolution happens on site. The HTTP interface confirms existence only.
    c = settings()
    s = Store(c.root / str(index()), c)
    try:
        return {"present": s.resolve(handle) is not None}
    finally:
        s.db.close()


@simulation.get("/status")
def status():
    c = settings()
    return {
        **state,
        "dataset": (c.root / "manifest.json").exists(),
        "clients": list(range(c.clients)),
        "checkpoints": [
            (c.root / str(i) / "encoder.pt").exists() for i in range(c.clients)
        ],
    }


@simulation.post("/jobs/{action}")
def start(action: str, tasks: BackgroundTasks):
    if action not in ("run", "evaluate", "train", "prepare", "build"):
        raise HTTPException(400)
    if not lock.acquire(False):
        raise HTTPException(409)
    state.clear()
    state.update(status="running")

    def job():
        try:
            report = execute(settings(), action)
            state.update(
                status="done", path=report["path"], metrics=report.get("global_metrics")
            )
        except Exception:
            state.update(status="failed")
        finally:
            lock.release()

    tasks.add_task(job)
    return {"accepted": True}
