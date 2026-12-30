"""Store the passages in Pinecone. Needs CHECKED_PINECONE_API_KEY in .env."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checked_answers.config import settings  # noqa: E402
from checked_answers.search import build_backend, load_passages  # noqa: E402

backend = build_backend(settings.model_copy(update={"search_backend": "pinecone"}),
                        load_passages(settings.passages_path))
print(f"{backend.upload()} passages stored in {settings.pinecone_index}")
