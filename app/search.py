"""Find passages in past meetings (the retrieval part of RAG)."""
import math
import re
from collections import Counter

STOP = set("the a an to of and or is are was we i it in on for with what who when "
           "how did do does be will our that this".split())


def words(text: str) -> list[str]:
    return [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def chunks(meetings: list[dict], size: int = 4) -> list[dict]:
    out = []
    for m in meetings:
        lines = [ln for ln in m["transcript"].splitlines() if ln.strip()]
        for start in range(0, len(lines), size - 1):  # one line of overlap
            out.append({"id": f"{m['id']}-{start}", "title": m["title"],
                        "text": "\n".join(lines[start:start + size])})
    return out


def keyword_search(query: str, docs: list[dict], k: int = 3) -> list[dict]:
    """A small TF-IDF ranking. Used in demo mode: no downloads needed."""
    bags = [Counter(words(d["text"])) for d in docs]
    df = Counter(w for bag in bags for w in bag)
    scored = []
    for doc, bag in zip(docs, bags):
        score = sum(bag[w] * math.log(1 + len(docs) / df[w]) for w in words(query) if w in bag)
        if score:
            scored.append((score, doc))
    return [d for _, d in sorted(scored, key=lambda x: -x[0])[:k]]


def vector_search(query: str, docs: list[dict], k: int = 3, embedding_function=None) -> list[dict]:
    """Semantic search with ChromaDB. Downloads a small embedding model on first use."""
    if not docs:
        return []
    import chromadb

    extra = {"embedding_function": embedding_function} if embedding_function else {}
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection("meetings", **extra)
    old = collection.get()["ids"]
    if old:
        collection.delete(ids=old)
    collection.add(ids=[d["id"] for d in docs], documents=[d["text"] for d in docs])
    hits = collection.query(query_texts=[query], n_results=min(k, len(docs)))["ids"][0]
    by_id = {d["id"]: d for d in docs}
    return [by_id[i] for i in hits]
