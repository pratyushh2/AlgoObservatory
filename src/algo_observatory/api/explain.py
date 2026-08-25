from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from algo_observatory.explain.pipeline import ExplainRequest, FailClosedResponse, GroundedResponse, explain

router = APIRouter(tags=["explain"])


@router.post("/explain", response_model=GroundedResponse | FailClosedResponse)
def explain_snapshot(body: ExplainRequest, request: Request) -> GroundedResponse | FailClosedResponse:
    client_id = request.client.host if request.client else "anonymous"
    try:
        return explain(body, client_id=client_id)
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail={"error": "rate_limited", "message": str(exc)}) from exc
