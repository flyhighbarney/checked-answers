"""Search by meaning with Pinecone Starter. Needs a free key in .env.

Not used until someone adds a key; see README for whether it has been run.
"""

from ..schemas import Hit, Passage
from .base import passage_text


class PineconeSearch:
    name = "pinecone"

    def __init__(self, passages: list[Passage], encoder, api_key: str, index_name: str, client=None):
        if client is None:
            if not api_key:
                raise ValueError("Set CHECKED_PINECONE_API_KEY in .env to use the Pinecone backend.")
            from pinecone import Pinecone

            client = Pinecone(api_key=api_key)
        self.by_id = {p.id: p for p in passages}
        self.encoder = encoder
        self.client = client
        self.index_name = index_name
        self.index = client.Index(index_name) if client.has_index(index_name) else None

    def _encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self.encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [[float(x) for x in v] for v in vectors]

    def upload(self) -> int:
        """Create the index if needed and store every passage."""
        items = list(self.by_id.values())
        vectors = self._encode([passage_text(p) for p in items])
        if self.index is None:
            from pinecone import ServerlessSpec

            self.client.create_index(name=self.index_name, dimension=len(vectors[0]), metric="cosine",
                                     spec=ServerlessSpec(cloud="aws", region="us-east-1"))
            self.index = self.client.Index(self.index_name)
        rows = [{"id": p.id, "values": v} for p, v in zip(items, vectors)]
        for start in range(0, len(rows), 100):
            self.index.upsert(vectors=rows[start:start + 100])
        return len(rows)

    def search(self, question: str, top_k: int) -> list[Hit]:
        if self.index is None:
            raise RuntimeError("The Pinecone index is empty. Run: python scripts/upload_pinecone.py")
        result = self.index.query(vector=self._encode([question])[0], top_k=top_k)
        return [Hit(passage=self.by_id[m["id"]], score=float(m["score"]))
                for m in result["matches"] if m["id"] in self.by_id]
