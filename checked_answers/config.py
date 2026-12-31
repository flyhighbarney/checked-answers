"""Settings. Every value can be changed in .env with the CHECKED_ prefix."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_prefix="CHECKED_", extra="ignore")

    database_url: str = f"sqlite:///{(ROOT / 'data' / 'checked.db').as_posix()}"
    passages_path: Path = ROOT / "data" / "passages.jsonl"
    index_dir: Path = ROOT / "data" / "index"
    model_cache: Path = ROOT / ".cache" / "models"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    search_backend: str = "local"  # "local" or "pinecone"
    pinecone_api_key: str = ""
    pinecone_index: str = "checked-answers"

    model_backend: str = "ollama"  # "ollama", or "transformers" (see local_model.py)
    hf_model: str = "Qwen/Qwen3-4B"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"

    top_k: int = 5
    # Below this similarity the app says "I'm not sure". Chosen on the dev questions only,
    # by evaluation/choose_threshold.py. It stops off-topic questions, not near misses.
    min_score: float = 0.34


settings = Settings()
