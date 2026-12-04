import asyncio
import random
import time

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from .config import settings
from .db import Base, engine
from .metrics import HTTP_LATENCY, HTTP_REQUESTS
from .routers import accounts, auth, transfers

app = FastAPI(title="Simulated Banking Platform", version="1.0.0")


def init_db(retries: int = 30, delay: float = 2.0) -> None:
    """Wait for the database (it may start after us in Kubernetes)."""
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


init_db()

app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(transfers.router)

_OPS_PATHS = {"/metrics", "/healthz", "/readyz"}


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path
    # Chaos injection (demo only): never applies to ops endpoints.
    if path not in _OPS_PATHS:
        if settings.chaos_latency_ms:
            await asyncio.sleep(settings.chaos_latency_ms / 1000)
        if settings.chaos_error_rate and random.random() < settings.chaos_error_rate:
            response = JSONResponse({"detail": "chaos: injected failure"}, status_code=500)
            _record(request, response, start)
            return response
    response = await call_next(request)
    _record(request, response, start)
    return response


def _record(request: Request, response: Response, start: float) -> None:
    route = request.scope.get("route")
    path = route.path if route else "unmatched"  # template, keeps label cardinality low
    if path in _OPS_PATHS:
        return
    HTTP_LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
    HTTP_REQUESTS.labels(request.method, path, str(response.status_code)).inc()


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}  # liveness: process is up


@app.get("/readyz", include_in_schema=False)
def readyz():
    try:  # readiness: can we reach the database?
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"status": "db_unavailable"}, status_code=503)
    return {"status": "ready"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
