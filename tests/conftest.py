import hashlib
import re

import numpy as np
import pytest
from fastapi.testclient import TestClient

from checked_answers.api import create_app
from checked_answers.config import Settings
from checked_answers.search import load_passages
from checked_answers.search.local import LocalSearch


class WordEncoder:
    """A tiny stand-in for the embedding model: fast, offline, same words give close vectors."""

    def encode(self, texts, **_):
        rows = np.zeros((len(texts), 512))
        for row, text in zip(rows, texts):
            for word in re.findall(r"[a-z]{4,}", text.lower()):
                row[int(hashlib.md5(word.encode()).hexdigest(), 16) % 512] += 1
            row /= np.linalg.norm(row) or 1
        return rows


class FakeModel:
    name = "fake-model"

    def __init__(self, text="Short naps can help. [1]", error=None):
        self.text, self.error, self.calls = text, error, []

    def reply(self, system, user):
        self.calls.append((system, user))
        if self.error:
            raise self.error
        return self.text

    def ready(self):
        return self.error is None


@pytest.fixture(scope="session")
def passages():
    return load_passages(Settings(_env_file=None).passages_path)


@pytest.fixture(scope="session")
def search(passages):
    return LocalSearch(passages, WordEncoder())


@pytest.fixture
def make_client(search):
    clients = []

    def make(model=None, **options):
        config = Settings(_env_file=None, **{"database_url": "sqlite://", "min_score": 0.05, **options})
        client = TestClient(create_app(config, search=search, model=model or FakeModel()))
        client.__enter__()
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.__exit__(None, None, None)
