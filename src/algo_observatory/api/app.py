from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from algo_observatory.api.models import (
    DijkstraIn,
    DistanceVectorIn,
    ErrorBody,
    MLFQIn,
    PriorityIn,
    RoundRobinIn,
)
from algo_observatory.api.explain import router as explain_router
from algo_observatory.engines.routing.dijkstra import dijkstra
from algo_observatory.engines.routing.distance_vector import distance_vector
from algo_observatory.engines.scheduling.common import EngineError
from algo_observatory.engines.scheduling.mlfq import mlfq
from algo_observatory.engines.scheduling.priority import priority_scheduling
from algo_observatory.engines.scheduling.round_robin import round_robin
from algo_observatory.examples import example_catalog
from algo_observatory.schemas.routing import GraphEdge, GraphInput
from algo_observatory.schemas.scheduling import ProcessSpec

app = FastAPI(title="Algo Observatory", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(explain_router)


def _error(status: int, error: str, message: str, details: list[str] | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ErrorBody(error=error, message=message, details=details).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(_request, exc: RequestValidationError) -> JSONResponse:
    details = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        details.append(f"{loc}: {err.get('msg')}")
    return _error(422, "validation_error", "Invalid request body", details)


@app.exception_handler(EngineError)
async def engine_handler(_request, exc: EngineError) -> JSONResponse:
    return _error(422, "engine_error", str(exc))


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/examples/{algorithm}")
def examples(algorithm: str) -> dict:
    catalog = example_catalog()
    if algorithm not in catalog:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": f"unknown algorithm: {algorithm}"})
    return {"algorithm": algorithm, "examples": catalog[algorithm]}


def _processes(items) -> list[ProcessSpec]:
    return [
        ProcessSpec(
            pid=p.pid,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            priority=p.priority,
        )
        for p in items
    ]


def _graph(body: DijkstraIn | DistanceVectorIn) -> GraphInput:
    return GraphInput(
        nodes=body.nodes,
        edges=[
            GraphEdge(source=e.source, target=e.target, weight=e.weight, directed=e.directed)
            for e in body.edges
        ],
        source=body.source,
    )


@app.post("/simulate/scheduling/round-robin")
def simulate_rr(body: RoundRobinIn) -> dict:
    run = round_robin(_processes(body.processes), body.time_quantum)
    return run.to_dict()


@app.post("/simulate/scheduling/mlfq")
def simulate_mlfq(body: MLFQIn) -> dict:
    run = mlfq(
        _processes(body.processes),
        quantums=body.quantums,
        aging_threshold=body.aging_threshold,
        boost_rule=body.boost_rule,
    )
    return run.to_dict()


@app.post("/simulate/scheduling/priority")
def simulate_priority(body: PriorityIn) -> dict:
    run = priority_scheduling(_processes(body.processes), preemptive=body.preemptive)
    return run.to_dict()


@app.post("/simulate/routing/dijkstra")
def simulate_dijkstra(body: DijkstraIn) -> dict:
    run = dijkstra(_graph(body))
    return run.to_dict()


@app.post("/simulate/routing/distance-vector")
def simulate_dv(body: DistanceVectorIn) -> dict:
    run = distance_vector(_graph(body), max_rounds=body.max_rounds)
    return run.to_dict()


def create_app() -> FastAPI:
    return app
