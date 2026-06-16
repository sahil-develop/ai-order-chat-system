import os
import uuid

import chromadb
from chromadb.utils import embedding_functions

import config

_client: chromadb.ClientAPI | None = None
_ef = None


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        os.makedirs(config.CHROMA_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    return _client


def _get_ef():
    global _ef
    if _ef is None:
        _ef = embedding_functions.DefaultEmbeddingFunction()
    return _ef


def _col_name(store_id: str) -> str:
    safe = store_id.replace("-", "_")
    return f"s_{safe}"[:63]


def _get_collection(store_id: str):
    return _get_client().get_or_create_collection(
        name=_col_name(store_id),
        embedding_function=_get_ef(),
        metadata={"hnsw:space": "cosine"},
    )


def _chunk(text: str, size: int = 400, overlap: int = 50) -> list[str]:
    words = text.split()
    if not words:
        return [text]
    chunks, i = [], 0
    while i < len(words):
        chunks.append(" ".join(words[i : i + size]))
        i += size - overlap
    return chunks


def add_policy(store_id: str, policy_type: str, content: str) -> str:
    collection = _get_collection(store_id)
    policy_id = str(uuid.uuid4())
    chunks = _chunk(content)
    collection.upsert(
        ids=[f"{policy_id}_{i}" for i in range(len(chunks))],
        documents=chunks,
        metadatas=[
            {"policy_type": policy_type, "policy_id": policy_id, "chunk": i}
            for i in range(len(chunks))
        ],
    )
    return policy_id


def search_policies(store_id: str, query: str, policy_type: str = "all", top_k: int = 4) -> list[dict]:
    collection = _get_collection(store_id)
    count = collection.count()
    if count == 0:
        return []
    kwargs: dict = {"query_texts": [query], "n_results": min(top_k, count)}
    if policy_type and policy_type != "all":
        kwargs["where"] = {"policy_type": policy_type}
    results = collection.query(**kwargs)
    out = []
    if results["documents"]:
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            out.append({"content": doc, "policy_type": meta.get("policy_type"), "policy_id": meta.get("policy_id")})
    return out


def list_policies(store_id: str) -> list[dict]:
    collection = _get_collection(store_id)
    if collection.count() == 0:
        return []
    results = collection.get(include=["metadatas"])
    seen: set = set()
    policies = []
    for meta in results["metadatas"]:
        pid = meta.get("policy_id")
        if pid not in seen:
            seen.add(pid)
            policies.append({"policy_id": pid, "policy_type": meta.get("policy_type")})
    return policies


def delete_policy(store_id: str, policy_id: str) -> int:
    collection = _get_collection(store_id)
    results = collection.get(where={"policy_id": policy_id}, include=["metadatas"])
    ids = results.get("ids", [])
    if ids:
        collection.delete(ids=ids)
    return len(ids)
