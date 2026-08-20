from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.services.vector_store import CandidateVectorStore


# ============================================================
# RESULT
# ============================================================

@dataclass
class HybridResult:
    candidate_id: str
    hybrid_score: float
    semantic_score: float
    lexical_score: float
    semantic_rank: int | None = None
    lexical_rank: int | None = None


# ============================================================
# HELPERS
# ============================================================

def _tokenize(text: str) -> list[str]:
    """
    Extract simple searchable tokens.

    We keep technical tokens such as:
    Python, FastAPI, RAG, C++, Node.js, AWS
    """

    return re.findall(
        r"[A-Za-z0-9+#.\-]+",
        text.lower(),
    )


def _fts_query(text: str) -> str:
    """
    Build a safe FTS5 OR query.

    Example:
        Python FastAPI RAG
    becomes approximately:
        "python" OR "fastapi" OR "rag"
    """

    tokens = _tokenize(text)

    if not tokens:
        return ""

    unique_tokens = list(
        dict.fromkeys(tokens)
    )

    escaped = [
        f'"{token.replace(chr(34), "")}"'
        for token in unique_tokens
    ]

    return " OR ".join(escaped)


def _rank_score(
    rank: int,
    constant: float = 60.0,
) -> float:
    """
    Reciprocal-rank style score.

    Higher-ranked results receive higher scores.
    """

    if rank <= 0:
        rank = 1

    return 1.0 / (
        constant + rank
    )


def _normalize_scores(
    values: dict[str, float],
) -> dict[str, float]:
    """
    Normalize arbitrary positive scores to 0–1.
    """

    if not values:
        return {}

    maximum = max(values.values())

    if maximum <= 0:
        return {
            key: 0.0
            for key in values
        }

    return {
        key: value / maximum
        for key, value in values.items()
    }


# ============================================================
# HYBRID SEARCH ENGINE
# ============================================================

class HybridSearchEngine:
    """
    Local hybrid retrieval engine.

    Retrieval:
        1. SQLite FTS5 lexical search
        2. FAISS semantic search
        3. Configurable rank fusion

    The class deliberately keeps storage/retrieval separate
    from later reranking and hard-requirement evaluation.
    """

    def __init__(
        self,
        dimension: int,
        database_path: str | Path = "data/search.db",
        semantic_weight: float = 0.65,
        lexical_weight: float = 0.35,
    ) -> None:

        if semantic_weight < 0:
            raise ValueError(
                "semantic_weight cannot be negative."
            )

        if lexical_weight < 0:
            raise ValueError(
                "lexical_weight cannot be negative."
            )

        total = (
            semantic_weight
            + lexical_weight
        )

        if total <= 0:
            raise ValueError(
                "At least one search weight must be > 0."
            )

        self.semantic_weight = (
            semantic_weight / total
        )

        self.lexical_weight = (
            lexical_weight / total
        )

        self.dimension = dimension

        self.database_path = Path(
            database_path
        )

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.vector_store = (
            CandidateVectorStore(
                dimension=dimension
            )
        )

        self._initialize_fts()

    # ========================================================
    # SQLITE / FTS5
    # ========================================================

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.database_path
        )

        connection.row_factory = (
            sqlite3.Row
        )

        return connection

    def _initialize_fts(self) -> None:
        """
        Create the FTS5 virtual table once.
        """

        with self._connect() as db:

            db.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS
                candidate_search
                USING fts5(
                    candidate_id UNINDEXED,
                    content
                )
                """
            )

            db.commit()

    # ========================================================
    # INDEXING
    # ========================================================

    def add_candidate(
        self,
        candidate_id: str,
        searchable_text: str,
        embedding: np.ndarray,
    ) -> None:
        """
        Add one candidate to both retrieval systems.
        """

        if not candidate_id:
            raise ValueError(
                "candidate_id is required."
            )

        if not searchable_text.strip():
            raise ValueError(
                "searchable_text cannot be empty."
            )

        # ----------------------------------------------------
        # FAISS
        # ----------------------------------------------------

        self.vector_store.add(
            candidate_id,
            embedding,
        )

        # ----------------------------------------------------
        # FTS5
        # ----------------------------------------------------

        with self._connect() as db:

            # Remove an older copy of this candidate.
            db.execute(
                """
                DELETE FROM candidate_search
                WHERE candidate_id = ?
                """,
                (candidate_id,),
            )

            db.execute(
                """
                INSERT INTO candidate_search (
                    candidate_id,
                    content
                )
                VALUES (?, ?)
                """,
                (
                    candidate_id,
                    searchable_text,
                ),
            )

            db.commit()

    def add_candidates(
        self,
        candidates: list[
            tuple[
                str,
                str,
                np.ndarray,
            ]
        ],
    ) -> None:
        """
        Add multiple candidates.

        Each tuple:
            (candidate_id, searchable_text, embedding)
        """

        for candidate_id, text, embedding in candidates:
            self.add_candidate(
                candidate_id,
                text,
                embedding,
            )

    # ========================================================
    # LEXICAL SEARCH
    # ========================================================

    def lexical_search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[tuple[str, float]]:
        """
        Search candidate text using SQLite FTS5.

        Returns:
            [(candidate_id, normalized_lexical_score)]
        """

        fts_query = _fts_query(query)

        if not fts_query:
            return []

        with self._connect() as db:

            rows = db.execute(
                """
                SELECT
                    candidate_id,
                    bm25(candidate_search) AS bm25_score
                FROM candidate_search
                WHERE candidate_search MATCH ?
                ORDER BY bm25_score
                LIMIT ?
                """,
                (
                    fts_query,
                    top_k,
                ),
            ).fetchall()

        if not rows:
            return []

        # SQLite FTS5 BM25 values are normally negative:
        # more negative = better match.
        #
        # We don't directly combine those raw values with
        # FAISS cosine scores. Instead, we convert the ranking
        # order into a stable rank score.
        scores: dict[str, float] = {}

        for rank, row in enumerate(
            rows,
            start=1,
        ):
            scores[
                row["candidate_id"]
            ] = _rank_score(rank)

        normalized = _normalize_scores(
            scores
        )

        ordered = sorted(
            normalized.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        return ordered

    # ========================================================
    # SEMANTIC SEARCH
    # ========================================================

    def semantic_search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 20,
    ) -> list[tuple[str, float]]:
        """
        Search candidate vectors using FAISS.

        Returns:
            [(candidate_id, semantic_score)]
        """

        results = self.vector_store.search(
            query_embedding,
            top_k=top_k,
        )

        if not results:
            return []

        scores = {
            result.candidate_id: result.score
            for result in results
        }

        # Cosine similarity should generally be [-1, 1].
        # Convert to [0, 1] before fusion.
        normalized = {
            candidate_id: max(
                0.0,
                min(
                    1.0,
                    (score + 1.0) / 2.0,
                ),
            )
            for candidate_id, score in scores.items()
        }

        return sorted(
            normalized.items(),
            key=lambda item: item[1],
            reverse=True,
        )

    # ========================================================
    # HYBRID SEARCH
    # ========================================================

    def search(
        self,
        query: str,
        query_embedding: np.ndarray,
        top_k: int = 20,
        retrieval_k: int = 50,
    ) -> list[HybridResult]:
        """
        Combine lexical + semantic retrieval.

        semantic_weight and lexical_weight are configurable
        when the engine is created.
        """

        semantic_results = (
            self.semantic_search(
                query_embedding,
                top_k=retrieval_k,
            )
        )

        lexical_results = (
            self.lexical_search(
                query,
                top_k=retrieval_k,
            )
        )

        semantic_scores = dict(
            semantic_results
        )

        lexical_scores = dict(
            lexical_results
        )

        semantic_ranks = {
            candidate_id: rank
            for rank, (
                candidate_id,
                _,
            ) in enumerate(
                semantic_results,
                start=1,
            )
        }

        lexical_ranks = {
            candidate_id: rank
            for rank, (
                candidate_id,
                _,
            ) in enumerate(
                lexical_results,
                start=1,
            )
        }

        candidate_ids = (
            set(semantic_scores)
            | set(lexical_scores)
        )

        combined: list[HybridResult] = []

        for candidate_id in candidate_ids:

            semantic_score = (
                semantic_scores.get(
                    candidate_id,
                    0.0,
                )
            )

            lexical_score = (
                lexical_scores.get(
                    candidate_id,
                    0.0,
                )
            )

            hybrid_score = (
                self.semantic_weight
                * semantic_score
                +
                self.lexical_weight
                * lexical_score
            )

            combined.append(
                HybridResult(
                    candidate_id=candidate_id,
                    hybrid_score=hybrid_score,
                    semantic_score=semantic_score,
                    lexical_score=lexical_score,
                    semantic_rank=semantic_ranks.get(
                        candidate_id
                    ),
                    lexical_rank=lexical_ranks.get(
                        candidate_id
                    ),
                )
            )

        combined.sort(
            key=lambda result: result.hybrid_score,
            reverse=True,
        )

        return combined[:top_k]