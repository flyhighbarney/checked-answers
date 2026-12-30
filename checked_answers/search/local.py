"""Search by meaning on this computer. No account needed."""

import hashlib
from pathlib import Path

import numpy as np

from ..schemas import Hit, Passage
from .base import passage_text


class LocalSearch:
    name = "local"

    def __init__(self, passages: list[Passage], encoder, index_dir: Path | None = None):
        self.passages = passages
        self.encoder = encoder
        self.vectors = self._load_or_build(index_dir)

    def _load_or_build(self, index_dir: Path | None) -> np.ndarray:
        texts = [passage_text(p) for p in self.passages]
        if index_dir is None:
            return self._encode(texts)
        model = getattr(getattr(self.encoder, "model_card_data", None), "base_model", "") or ""
        key = hashlib.sha256("\n".join([model, *texts]).encode()).hexdigest()[:16]
        path = index_dir / f"vectors-{key}.npy"
        if path.exists():
            return np.load(path)
        vectors = self._encode(texts)
        index_dir.mkdir(parents=True, exist_ok=True)
        np.save(path, vectors)
        return vectors

    def _encode(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False))

    def search(self, question: str, top_k: int) -> list[Hit]:
        scores = self.vectors @ self._encode([question])[0]
        best = np.argsort(-scores, kind="stable")[:top_k]
        return [Hit(passage=self.passages[i], score=float(scores[i])) for i in best]
