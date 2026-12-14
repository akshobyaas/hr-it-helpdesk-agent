"""Chunk + embed every policy doc and (re)load them into the pgvector table.

Run:  python -m helpdesk.rag.ingest
Idempotent: the table is replaced on each run, inside one transaction.
"""
from __future__ import annotations

import time

import psycopg
from pgvector.psycopg import register_vector

from helpdesk.config import settings
from helpdesk.rag.chunking import load_chunks
from helpdesk.rag.embeddings import embed


def ingest() -> int:
    chunks = load_chunks(settings.docs_dir)
    if not chunks:
        raise SystemExit(f"No markdown files found in {settings.docs_dir}")
    vectors = embed([c.embed_text for c in chunks], "RETRIEVAL_DOCUMENT")

    conn = None
    for attempt in range(15):  # the database may still be finishing its init scripts
        try:
            conn = psycopg.connect(settings.admin_database_url)
            break
        except psycopg.OperationalError:
            print(f"Database not ready, retrying ({attempt + 1}/15)...", flush=True)
            time.sleep(2)
    if conn is None:
        raise SystemExit("Could not connect to the database")
    with conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute("TRUNCATE policy_chunks RESTART IDENTITY")
            cur.executemany(
                """INSERT INTO policy_chunks (source, doc_title, section, content, embedding)
                   VALUES (%s, %s, %s, %s, %s)""",
                [(c.source, c.doc_title, c.section, c.content, v) for c, v in zip(chunks, vectors)],
            )
        conn.commit()
    return len(chunks)


if __name__ == "__main__":
    n = ingest()
    print(f"Ingested {n} chunks from {settings.docs_dir}")
