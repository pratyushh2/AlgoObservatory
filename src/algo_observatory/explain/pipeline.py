from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field, model_validator

logger = logging.getLogger("algo_observatory.explain")
CORPUS_ROOT = Path(__file__).resolve().parents[3] / "corpus"
SIMILARITY_THRESHOLD = 0.5
CACHE_SIZE = 256
RATE_LIMIT_WINDOW = 60.0
RATE_LIMIT_MAX = 30

ALGORITHM_ALIASES = {"round-robin": "round_robin", "round_robin": "round_robin", "priority_preemptive": "priority", "priority_non_preemptive": "priority", "distance-vector": "distance_vector", "distance_vector": "distance_vector", "mlfq": "mlfq", "priority": "priority", "dijkstra": "dijkstra"}
EVENTS = {
    "round_robin": {"init", "arrived", "dispatched", "quantum_expired", "completed", "idle", "finished"},
    "mlfq": {"init", "arrived", "dispatched", "quantum_expired", "completed", "demoted", "boosted", "idle", "finished"},
    "priority": {"init", "arrived", "dispatched", "completed", "preempted", "idle", "finished"},
    "dijkstra": {"init", "extract_min", "relaxed", "visited", "finished"},
    "distance_vector": {"init", "round", "converged", "finished"},
}

class ExplainRequest(BaseModel):
    algorithm: str
    event_type: str
    snapshot: dict[str, Any]
    previous_snapshot: dict[str, Any] | None = None

    @model_validator(mode="after")
    def valid_event(self) -> "ExplainRequest":
        canonical = ALGORITHM_ALIASES.get(self.algorithm)
        if canonical is None or self.event_type not in EVENTS[canonical]:
            raise ValueError(f"unsupported algorithm/event combination: {self.algorithm}/{self.event_type}")
        return self

class Citation(BaseModel):
    source: str
    passage: str
    section: str | None = None

class RetrievedEvidence(BaseModel):
    source: str
    passage: str
    similarity: float = Field(ge=0, le=1)

class GroundedResponse(BaseModel):
    grounded: bool = True
    explanation: str
    citations: list[Citation]
    confidence: float = Field(ge=0, le=1)

class FailClosedResponse(BaseModel):
    grounded: bool = False
    reason: str
    retrieved_evidence: list[RetrievedEvidence]

@dataclass(frozen=True)
class Passage:
    source: str
    section: str
    text: str
    algorithm: str
    event_types: frozenset[str]


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z][a-z0-9_]+", text.lower()))


def load_corpus() -> list[Passage]:
    passages: list[Passage] = []
    for path in sorted(CORPUS_ROOT.rglob("*.md")):
        algorithm = "distance_vector" if path.stem == "distance_vector" else path.stem
        section = ""
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw.startswith("## "):
                section = raw[3:].strip()
            elif raw.strip() and section:
                event_types = {
                    "quantum expiry": "quantum_expired", "dispatch": "dispatched", "completion": "completed", "demotion": "demoted", "aging promotion": "boosted", "preemption": "preempted", "extract minimum": "extract_min", "edge relaxation": "relaxed", "routing update": "round", "synchronous round": "round", "convergence": "converged",
                }
                matched = frozenset(event for phrase, event in event_types.items() if phrase in section.lower())
                passages.append(Passage(path.name, section, raw.strip(), algorithm, matched))
    return passages

CORPUS = load_corpus()
_CACHE: OrderedDict[str, GroundedResponse | FailClosedResponse] = OrderedDict()
_REQUESTS: dict[str, list[float]] = {}


def build_query(algorithm: str, event_type: str, snapshot: dict[str, Any]) -> str:
    canonical = ALGORITHM_ALIASES[algorithm]
    event_terms = event_type.replace("_", " ")
    values = []
    for key in ("running", "current_node"):
        if snapshot.get(key): values.append(str(snapshot[key]))
    return f"{canonical.replace('_', ' ')} {event_terms} algorithm rule decision {' '.join(values)}"


def retrieve(query: str, algorithm: str, event_type: str, top_k: int = 3) -> list[RetrievedEvidence]:
    query_tokens = _tokenize(query)
    ranked: list[tuple[float, Passage]] = []
    for passage in CORPUS:
        if passage.algorithm != ALGORITHM_ALIASES[algorithm]:
            continue
        passage_tokens = _tokenize(passage.text + " " + passage.section)
        overlap = len(query_tokens & passage_tokens) / max(len(query_tokens), 1)
        event_boost = 0.35 if event_type in passage.event_types else 0
        score = min(1.0, overlap + event_boost)
        ranked.append((score, passage))
    ranked.sort(key=lambda item: (-item[0], item[1].source, item[1].section))
    return [RetrievedEvidence(source=item[1].source, passage=item[1].text, similarity=round(item[0], 4)) for item in ranked[:top_k]]


def _cache_key(request: ExplainRequest) -> str:
    relevant = {"algorithm": request.algorithm, "event_type": request.event_type, "snapshot": request.snapshot, "previous": request.previous_snapshot}
    return hashlib.sha256(json.dumps(relevant, sort_keys=True).encode()).hexdigest()


def _direct_response(evidence: RetrievedEvidence) -> GroundedResponse:
    return GroundedResponse(explanation=f"Direct source passage: {evidence.passage}", citations=[Citation(source=evidence.source, passage=evidence.passage, section=None)], confidence=evidence.similarity)


def verify_explanation(explanation: str, citations: list[Citation]) -> bool:
    source_tokens = _tokenize(" ".join(citation.passage for citation in citations))
    stopwords = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "if", "in", "is", "it", "of", "on", "or", "the", "then", "this", "to", "when", "with"}
    sentences = [sentence for sentence in re.split(r"[.!?]+", explanation) if sentence.strip()]
    return bool(sentences) and all((_tokenize(sentence) - stopwords) <= source_tokens for sentence in sentences)


def generate_grounded(request: ExplainRequest, evidence: list[RetrievedEvidence]) -> GroundedResponse:
    """Use Groq/LangChain when configured; otherwise return a cited source excerpt.

    The local fallback is deliberately extractive, so development never invents
    prose and production can still operate without an LLM credential.
    """
    if not evidence:
        raise ValueError("evidence is required")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return _direct_response(evidence[0])
    try:
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_groq import ChatGroq
        prompt = ChatPromptTemplate.from_messages([("system", "Answer only from the passage. Return a concise explanation with no unsupported claims."), ("human", "Algorithm: {algorithm}\nEvent: {event}\nPassage: {passage}")])
        response = (prompt | ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"), api_key=api_key, temperature=0)).invoke({"algorithm": request.algorithm, "event": request.event_type, "passage": evidence[0].passage})
        explanation = str(response.content).strip()
        citations = [Citation(source=evidence[0].source, passage=evidence[0].passage, section=None)]
        if verify_explanation(explanation, citations):
            return GroundedResponse(explanation=explanation, citations=citations, confidence=evidence[0].similarity)
        retry = (prompt | ChatGroq(model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"), api_key=api_key, temperature=0)).invoke({"algorithm": request.algorithm, "event": request.event_type, "passage": evidence[0].passage + " Quote only wording directly supported by this passage."})
        retry_text = str(retry.content).strip()
        if verify_explanation(retry_text, citations):
            return GroundedResponse(explanation=retry_text, citations=citations, confidence=evidence[0].similarity)
    except Exception as exc:
        logger.warning("grounded generation unavailable; using direct passage fallback: %s", exc)
    return _direct_response(evidence[0])


def explain(request: ExplainRequest, client_id: str = "anonymous") -> GroundedResponse | FailClosedResponse:
    now = time.monotonic()
    recent = [stamp for stamp in _REQUESTS.get(client_id, []) if now - stamp < RATE_LIMIT_WINDOW]
    if len(recent) >= RATE_LIMIT_MAX:
        raise PermissionError("explain rate limit exceeded")
    _REQUESTS[client_id] = recent + [now]
    key = _cache_key(request)
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    query = build_query(request.algorithm, request.event_type, request.snapshot)
    evidence = retrieve(query, request.algorithm, request.event_type)
    top_score = evidence[0].similarity if evidence else 0.0
    grounded = top_score >= SIMILARITY_THRESHOLD
    logger.info("explain retrieval query=%r top_score=%.4f grounded=%s", query, top_score, grounded)
    if not grounded:
        result: GroundedResponse | FailClosedResponse = FailClosedResponse(reason="No sufficiently relevant source passage was found for this algorithmic state.", retrieved_evidence=evidence)
    else:
        result = generate_grounded(request, evidence)
    _CACHE[key] = result
    _CACHE.move_to_end(key)
    while len(_CACHE) > CACHE_SIZE: _CACHE.popitem(last=False)
    return result


def reset_state() -> None:
    _CACHE.clear()
    _REQUESTS.clear()
