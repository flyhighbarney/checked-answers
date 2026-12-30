"""One small interface for every search backend."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from ..config import Settings
from ..schemas import Hit, Passage


class SearchBackend(Protocol):
    name: str

    def search(self, question: str, top_k: int) -> list[Hit]:
        """Best matches first."""


def load_passages(path: Path) -> list[Passage]:
    with path.open(encoding="utf-8") as fh:
        return [Passage(**json.loads(line)) for line in fh if line.strip()]


def passage_text(passage: Passage) -> str:
    """What gets indexed: page title and heading give a short passage its topic."""
    return f"{passage.title}. {passage.heading}. {passage.text}"


@lru_cache
def get_encoder(model_name: str, cache_dir: str):
    from sentence_transformers import SentenceTransformer

    options = {"cache_folder": cache_dir, "device": "cpu"}
    try:  # use the saved copy, without contacting the internet
        return SentenceTransformer(model_name, local_files_only=True, **options)
    except OSError:  # first run: download it
        return SentenceTransformer(model_name, **options)


def build_backend(settings: Settings, passages: list[Passage]) -> SearchBackend:
    encoder = get_encoder(settings.embedding_model, str(settings.model_cache))
    if settings.search_backend == "local":
        from .local import LocalSearch

        return LocalSearch(passages, encoder, settings.index_dir)
    if settings.search_backend == "pinecone":
        from .pinecone_backend import PineconeSearch

        return PineconeSearch(passages, encoder, settings.pinecone_api_key, settings.pinecone_index)
    raise ValueError(f"Unknown search backend: {settings.search_backend}")
