from __future__ import annotations

import hashlib
import math
from typing import Protocol

from backend.app.core.config import Settings
from backend.app.repositories.memory_repository import tokenize_query


class EmbeddingProvider(Protocol):
    def embed(self, text: str) -> list[float]:
        ...


class LocalHashEmbeddingProvider:
    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions
        self.cache_key = f"local-hash-{dimensions}"

    def embed(self, text: str) -> list[float]:
        vector = [0.0 for _ in range(self.dimensions)]
        tokens = tokenize_query(text) or [text.strip().lower()]

        for token in tokens:
            if not token:
                continue
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0:
            return vector
        return [value / magnitude for value in vector]


class OpenAIEmbeddingProvider:
    def __init__(self, *, api_key: str, model: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.cache_key = f"openai:{model}"

    def embed(self, text: str) -> list[float]:
        try:
            from openai import OpenAI
        except ModuleNotFoundError as exc:
            raise RuntimeError("OpenAI embeddings require the openai Python package.") from exc

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        client = OpenAI(**client_kwargs)
        response = client.embeddings.create(model=self.model, input=text)
        return list(response.data[0].embedding)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0

    size = min(len(left), len(right))
    numerator = sum(left[index] * right[index] for index in range(size))
    left_magnitude = math.sqrt(sum(value * value for value in left[:size]))
    right_magnitude = math.sqrt(sum(value * value for value in right[:size]))
    if left_magnitude == 0 or right_magnitude == 0:
        return 0.0
    return numerator / (left_magnitude * right_magnitude)


def build_embedding_provider(settings: Settings) -> EmbeddingProvider:
    if settings.ai_provider.lower() == "openai" and settings.openai_api_key:
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_embedding_model,
            base_url=settings.openai_base_url,
        )

    return LocalHashEmbeddingProvider()
