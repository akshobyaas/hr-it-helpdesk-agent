"""Embedding backends: Gemini for real use, a deterministic hashing embedder for offline tests."""
from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache
from typing import Literal

from helpdesk.config import settings

TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


def _normalise(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@lru_cache(maxsize=1)
def _client():
    from google import genai
    return genai.Client(api_key=settings.google_api_key)


def _gemini_embed(texts: list[str], task_type: TaskType) -> list[list[float]]:
    from google.genai import types

    out: list[list[float]] = []
    for i in range(0, len(texts), 100):  # API batch limit
        resp = _client().models.embed_content(
            model=settings.embedding_model,
            contents=texts[i:i + 100],
            config=types.EmbedContentConfig(
                task_type=task_type, output_dimensionality=settings.embedding_dim
            ),
        )
        # Truncated (non-3072) Gemini embeddings are not unit length; normalise for cosine.
        out.extend(_normalise(list(e.values)) for e in resp.embeddings)
    return out


def _fake_embed(texts: list[str]) -> list[list[float]]:
    """Bag-of-words feature hashing. Deterministic, no network; good enough for tests."""
    dim = settings.embedding_dim
    vectors = []
    for text in texts:
        vec = [0.0] * dim
        for tok in re.findall(r"[a-z0-9]+", text.lower()):
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            vec[h % dim] += 1.0
        vectors.append(_normalise(vec))
    return vectors


def embed(texts: list[str], task_type: TaskType) -> list[list[float]]:
    if settings.embeddings_provider == "fake":
        return _fake_embed(texts)
    return _gemini_embed(texts, task_type)
