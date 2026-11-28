"""Embedding top-k ranking of tools for the embedding bench (#13).

Each tool's text is embedded once at startup; each line is embedded once per check, and the non-core tools are
ranked by cosine similarity. Embedders are LM Studio models behind the OpenAI-compatible /v1/embeddings route.

Embedders:
  nomic      text-embedding-nomic-embed-text-v1.5, with search_query: and search_document: prefixes
  nomic_raw  the same model with no prefixes
  e5         text-embedding-multilingual-e5-large-instruct: an instruct line on the query, nothing on tool text

Doc modes:
  desc  one vector per tool: "name: description"
  ex    the desc vector plus one per example request in tool_queries.py (3 English, 3 Japanese); a tool scores
        the best cosine over its vectors (multi-vector max, as in Re-Invoke)
"""

from __future__ import annotations

import math
import time
from collections.abc import Sequence
from dataclasses import dataclass

import httpx2

from tool_queries import QUERIES

E5_INSTRUCT = "Instruct: Given a user request, retrieve the tool that handles it\nQuery: "


@dataclass(frozen=True)
class Embedder:
    name: str
    model: str
    query_prefix: str
    doc_prefix: str


EMBEDDERS: dict[str, Embedder] = {
    "nomic": Embedder("nomic", "text-embedding-nomic-embed-text-v1.5", "search_query: ", "search_document: "),
    "nomic_raw": Embedder("nomic_raw", "text-embedding-nomic-embed-text-v1.5", "", ""),
    "e5": Embedder("e5", "text-embedding-multilingual-e5-large-instruct", E5_INSTRUCT, ""),
}
DOC_MODES = ("desc", "ex")


def _unit(vec: Sequence[float]) -> tuple[float, ...]:
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return tuple(x / norm for x in vec)


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class EmbedClient:
    """One persistent HTTP client, as the app keeps one."""

    def __init__(self, base_url: str, timeout_s: float = 30.0) -> None:
        self._base = base_url.rstrip("/")
        self._http = httpx2.Client(timeout=timeout_s)

    def embed(self, model: str, texts: Sequence[str]) -> list[tuple[float, ...]]:
        response = self._http.post(f"{self._base}/embeddings", json={"model": model, "input": list(texts)})
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda item: item["index"])
        if len(data) != len(texts):
            raise RuntimeError(f"{model}: {len(data)} vectors for {len(texts)} texts")
        return [_unit(item["embedding"]) for item in data]

    def close(self) -> None:
        self._http.close()


def doc_texts(spec, mode: str) -> list[str]:
    """The texts embedded for one tool."""
    texts = [f"{spec.name}: {spec.description}"]
    if mode == "ex":
        texts += [*QUERIES[spec.name]["en"], *QUERIES[spec.name]["ja"]]
    return texts


class ToolIndex:
    """Vectors for every tool in specs, for one embedder and doc mode."""

    def __init__(self, client: EmbedClient, embedder: Embedder, mode: str, specs: Sequence) -> None:
        self.client = client
        self.embedder = embedder
        self.mode = mode
        self.vectors: dict[str, list[tuple[float, ...]]] = {}
        for spec in specs:
            texts = [embedder.doc_prefix + text for text in doc_texts(spec, mode)]
            self.vectors[spec.name] = client.embed(embedder.model, texts)

    def query(self, line: str) -> tuple[tuple[float, ...], float]:
        """The line's vector and the embedding call's wall-clock ms."""
        t0 = time.perf_counter()
        vec = self.client.embed(self.embedder.model, [self.embedder.query_prefix + line])[0]
        return vec, (time.perf_counter() - t0) * 1000

    def rank(self, vec: Sequence[float], names: Sequence[str]) -> list[tuple[str, float]]:
        """names sorted by best cosine, highest first; ties keep the given order."""
        scored = [(name, max(_dot(vec, v) for v in self.vectors[name])) for name in names]
        return sorted(scored, key=lambda item: -item[1])
