# Explain Pipeline

`POST /explain` accepts an algorithm identifier, an existing snapshot object, its event type, and an optional previous snapshot. The endpoint validates the event against the event vocabulary already used by the simulation schemas.

## Corpus

The auditable corpus is in `corpus/os` and `corpus/networks`. These are original, concise rule summaries rather than scraped textbook passages. Each paragraph is a semantic chunk for one explainable rule. `scripts/build_corpus_index.py` can embed the chunks with `all-MiniLM-L6-v2` and persist them in `.data/chroma` after installing the optional `rag` dependencies.

The API currently uses a dependency-free lexical retriever over the same chunks so the backend remains installable and testable without downloading a model. The optional Chroma index is for regeneration and deployment environments that provide the RAG dependencies.

## Retrieval and threshold

The query is constructed only from structured request data: canonical algorithm, event type, and relevant current entity fields. The top three candidates are returned with scores. The threshold is `0.5`; event-rule matches receive a deterministic boost, and every threshold decision is logged with the generated query, score, and branch.

If the top score is below the threshold, the endpoint returns `grounded: false`, includes retrieved evidence, and does not invoke any generator.

## Generation and verification

When `GROQ_API_KEY` is configured, LangChain and Groq generate a short explanation from the top cited passage. A verification pass checks every non-stopword claim token against the cited text. One stricter generation retry is attempted by the provider path; if verification still fails or the provider is unavailable, the service returns the source passage directly as a grounded extractive explanation. This fallback is safer than unverified model prose.

Without `GROQ_API_KEY`, direct cited passages are the intentional local behavior. No unsupported explanation is generated.

## Cache and rate limit

Successful and fail-closed responses use a bounded 256-entry in-memory LRU keyed by algorithm, event, snapshot, and previous snapshot. Requests are limited to 30 per client per 60-second window. This is process-local and should be replaced with shared infrastructure if the API is deployed across multiple workers.

## Tests

`tests/test_explain.py` covers one grounded event for each algorithm, invalid event combinations, fail-closed no-generator behavior, and verifier rejection of unsupported claims.
