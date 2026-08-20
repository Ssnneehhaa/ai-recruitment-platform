from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np


@dataclass
class VectorResult:
    candidate_id: str
    score: float


class CandidateVectorStore:
    """
    Local FAISS vector store for candidate embeddings.

    We use cosine similarity by storing normalized vectors
    in IndexFlatIP (inner product).
    """

    def __init__(
        self,
        dimension: int,
    ) -> None:
        self.dimension = dimension

        self.index = faiss.IndexFlatIP(
            dimension
        )

        self.candidate_ids: list[str] = []

    def add(
        self,
        candidate_id: str,
        embedding: np.ndarray,
    ) -> None:
        vector = np.asarray(
            embedding,
            dtype=np.float32,
        ).reshape(1, -1)

        if vector.shape[1] != self.dimension:
            raise ValueError(
                f"Expected embedding dimension "
                f"{self.dimension}, got "
                f"{vector.shape[1]}"
            )

        # Qwen embeddings are normalized in our
        # embedding service, but normalize again here
        # to keep this store safe if another caller is used.
        faiss.normalize_L2(vector)

        self.index.add(vector)

        self.candidate_ids.append(
            candidate_id
        )

    def add_many(
        self,
        candidate_ids: list[str],
        embeddings: np.ndarray,
    ) -> None:
        vectors = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        if vectors.ndim != 2:
            raise ValueError(
                "Embeddings must be a 2D array."
            )

        if vectors.shape[1] != self.dimension:
            raise ValueError(
                f"Expected embedding dimension "
                f"{self.dimension}, got "
                f"{vectors.shape[1]}"
            )

        if len(candidate_ids) != len(vectors):
            raise ValueError(
                "candidate_ids and embeddings "
                "must have the same length."
            )

        faiss.normalize_L2(vectors)

        self.index.add(vectors)

        self.candidate_ids.extend(
            candidate_ids
        )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
    ) -> list[VectorResult]:

        if self.index.ntotal == 0:
            return []

        query = np.asarray(
            query_embedding,
            dtype=np.float32,
        ).reshape(1, -1)

        if query.shape[1] != self.dimension:
            raise ValueError(
                f"Expected query dimension "
                f"{self.dimension}, got "
                f"{query.shape[1]}"
            )

        faiss.normalize_L2(query)

        actual_k = min(
            top_k,
            self.index.ntotal,
        )

        scores, indices = (
            self.index.search(
                query,
                actual_k,
            )
        )

        results: list[VectorResult] = []

        for score, index in zip(
            scores[0],
            indices[0],
        ):
            if index < 0:
                continue

            results.append(
                VectorResult(
                    candidate_id=self.candidate_ids[
                        int(index)
                    ],
                    score=float(score),
                )
            )

        return results

    def save(
        self,
        directory: str | Path,
    ) -> None:
        directory = Path(directory)
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        faiss.write_index(
            self.index,
            str(
                directory / "candidates.faiss"
            ),
        )

        ids_path = (
            directory
            / "candidate_ids.txt"
        )

        ids_path.write_text(
            "\n".join(
                self.candidate_ids
            ),
            encoding="utf-8",
        )

    @classmethod
    def load(
        cls,
        directory: str | Path,
        dimension: int,
    ) -> "CandidateVectorStore":

        directory = Path(directory)

        index_path = (
            directory
            / "candidates.faiss"
        )

        ids_path = (
            directory
            / "candidate_ids.txt"
        )

        store = cls(
            dimension=dimension
        )

        if not index_path.exists():
            return store

        store.index = faiss.read_index(
            str(index_path)
        )

        if ids_path.exists():
            content = ids_path.read_text(
                encoding="utf-8"
            )

            store.candidate_ids = (
                content.splitlines()
                if content
                else []
            )

        return store