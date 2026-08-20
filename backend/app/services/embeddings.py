from __future__ import annotations

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """
    Load the embedding model once and reuse it.

    The first call downloads the model from Hugging Face.
    Later calls reuse the local cached model.
    """
    return SentenceTransformer(
        MODEL_NAME,
        trust_remote_code=True,
    )


def _prepare_text(text: str) -> str:
    """
    Normalize text before embedding.
    """
    text = text.strip()

    if not text:
        return ""

    # Avoid unnecessarily huge inputs.
    return text[:20000]


def embed_text(
    text: str,
) -> np.ndarray:
    """
    Create a normalized embedding for one text.
    """

    text = _prepare_text(text)

    if not text:
        raise ValueError(
            "Cannot embed empty text."
        )

    model = get_embedding_model()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    return embedding.astype(
        np.float32
    )


def embed_texts(
    texts: list[str],
) -> np.ndarray:
    """
    Create normalized embeddings for multiple texts.
    """

    cleaned = [
        _prepare_text(text)
        for text in texts
    ]

    if not any(cleaned):
        raise ValueError(
            "Cannot embed an empty text list."
        )

    model = get_embedding_model()

    embeddings = model.encode(
        cleaned,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    )

    return embeddings.astype(
        np.float32
    )


def cosine_similarity(
    first: np.ndarray,
    second: np.ndarray,
) -> float:
    """
    Calculate cosine similarity.

    Because embeddings are normalized, the dot product
    is equivalent to cosine similarity.
    """

    if first.shape != second.shape:
        raise ValueError(
            "Embedding shapes do not match."
        )

    score = float(
        np.dot(first, second)
    )

    # Protect against tiny floating point overshoots.
    return max(
        -1.0,
        min(1.0, score),
    )