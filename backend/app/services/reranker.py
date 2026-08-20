from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from sentence_transformers import CrossEncoder


MODEL_NAME = "cross-encoder/ettin-reranker-68m-v1"


@dataclass
class RerankResult:
    candidate_id: str
    score: float
    rank: int


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:
    """
    Load the reranker once and reuse it.

    The first call downloads the model from Hugging Face.
    Later calls reuse the local cache.
    """

    return CrossEncoder(
        MODEL_NAME,
        max_length=512,
    )


def _normalize_scores(
    scores: np.ndarray,
) -> np.ndarray:
    """
    Convert arbitrary reranker scores into 0-1 values
    using min-max normalization within the current batch.
    """

    scores = np.asarray(
        scores,
        dtype=np.float32,
    )

    if scores.size == 0:
        return scores

    minimum = float(scores.min())
    maximum = float(scores.max())

    if maximum == minimum:
        return np.ones_like(scores)

    return (
        (scores - minimum)
        / (maximum - minimum)
    )


def rerank(
    query: str,
    candidates: list[
        tuple[str, str]
    ],
    top_k: int = 10,
) -> list[RerankResult]:
    """
    Rerank candidate texts against a job/query.

    candidates:
        [
            ("candidate_id", "candidate text"),
            ...
        ]

    Returns candidates ordered from strongest
    to weakest reranker score.
    """

    if not query.strip():
        raise ValueError(
            "query cannot be empty."
        )

    if not candidates:
        return []

    pairs = [
        (
            query,
            candidate_text,
        )
        for _, candidate_text in candidates
    ]

    model = get_reranker()

    raw_scores = model.predict(
        pairs,
        batch_size=8,
        show_progress_bar=False,
    )

    normalized_scores = _normalize_scores(
        raw_scores
    )

    ranked = sorted(
        zip(
            candidates,
            normalized_scores,
        ),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    results: list[RerankResult] = []

    for rank, (
        (candidate_id, _),
        score,
    ) in enumerate(
        ranked[:top_k],
        start=1,
    ):
        results.append(
            RerankResult(
                candidate_id=candidate_id,
                score=float(score),
                rank=rank,
            )
        )

    return results


def rerank_candidates(
    query: str,
    candidate_profiles: dict[
        str,
        str,
    ],
    top_k: int = 10,
) -> list[RerankResult]:
    """
    Convenience wrapper.

    Example:

        candidate_profiles = {
            "c1": "Python FastAPI RAG engineer...",
            "c2": "Java Spring backend developer...",
        }
    """

    candidates = list(
        candidate_profiles.items()
    )

    return rerank(
        query=query,
        candidates=candidates,
        top_k=top_k,
    )