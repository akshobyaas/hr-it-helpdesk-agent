"""Vector search over the policy chunks in pgvector."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from helpdesk.config import settings
from helpdesk.rag.embeddings import embed


@dataclass
class Hit:
    source: str
    doc_title: str
    section: str
    content: str
    score: float

    @property
    def citation(self) -> str:
        return f"{self.source} › {self.section}"


def search(query: str, k: int | None = None, min_score: float | None = None) -> list[Hit]:
    k = k or settings.rag_top_k
    min_score = settings.rag_min_score if min_score is None else min_score
    qvec = np.array(embed([query], "RETRIEVAL_QUERY")[0], dtype=np.float32)

    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)
        rows = conn.execute(
            """SELECT source, doc_title, section, content, 1 - (embedding <=> %s) AS score
               FROM policy_chunks ORDER BY embedding <=> %s LIMIT %s""",
            (qvec, qvec, k),
        ).fetchall()
    return [Hit(*r[:4], float(r[4])) for r in rows if float(r[4]) >= min_score]
