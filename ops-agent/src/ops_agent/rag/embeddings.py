"""Embeddings for the runbook index.

`lexical` counts tokens. It is free, deterministic, and good enough to prove
the Chroma path in tests. It does not understand synonyms. `ollama` uses
nomic-embed-text, which does.
"""

from __future__ import annotations

import math
import os
import re

from langchain_core.embeddings import Embeddings

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class LexicalEmbeddings(Embeddings):
    """Bag-of-tokens vectors. Fit on the corpus before you embed a query."""

    def __init__(self) -> None:
        self.vocab: dict[str, int] = {}

    def fit(self, texts: list[str]) -> None:
        vocab: dict[str, int] = {}
        for text in texts:
            for token in tokenize(text):
                if token not in vocab:
                    vocab[token] = len(vocab)
        if not vocab:
            vocab["empty"] = 0
        self.vocab = vocab

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not self.vocab:
            self.fit(texts)
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        if not self.vocab:
            raise RuntimeError("LexicalEmbeddings.fit() was not called")
        return self._vector(text)

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * len(self.vocab)
        for token in tokenize(text):
            index = self.vocab.get(token)
            if index is not None:
                vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def build_embeddings(mode: str | None = None) -> Embeddings:
    selected = (mode or os.getenv("OPS_AGENT_EMBEDDINGS", "hash")).lower()
    if selected in {"hash", "lexical"}:
        return LexicalEmbeddings()
    if selected == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(
            model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        )
    raise ValueError("OPS_AGENT_EMBEDDINGS must be 'hash' or 'ollama'")
