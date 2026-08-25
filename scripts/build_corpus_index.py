"""Build the optional persistent Chroma index from the auditable Markdown corpus.

Run from the repository root after installing ``pip install -e .[rag]``.
The API has a dependency-free lexical fallback for local/test environments.
"""
from __future__ import annotations

from pathlib import Path

from algo_observatory.explain.pipeline import CORPUS, _tokenize


def main() -> None:
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise SystemExit("Install optional RAG dependencies with: pip install -e .[rag]") from exc

    root = Path(".data/chroma")
    client = chromadb.PersistentClient(path=str(root))
    collection = client.get_or_create_collection("algo-observatory-corpus", metadata={"hnsw:space": "cosine"})
    model = SentenceTransformer("all-MiniLM-L6-v2")
    texts = [passage.text for passage in CORPUS]
    collection.upsert(
        ids=[f"{passage.algorithm}:{passage.source}:{passage.section}" for passage in CORPUS],
        documents=texts,
        metadatas=[{"algorithm": passage.algorithm, "section": passage.section, "source": passage.source} for passage in CORPUS],
        embeddings=model.encode(texts).tolist(),
    )
    print(f"Indexed {len(CORPUS)} passages in {root}")


if __name__ == "__main__":
    main()
