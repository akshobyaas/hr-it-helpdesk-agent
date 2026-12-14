"""Split markdown policy docs into section-aware chunks.

Chunks follow the document's own `##` headings, so every chunk maps to a citable
"document › section" source. Long sections are split on paragraph boundaries.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MAX_CHARS = 1200


@dataclass
class Chunk:
    source: str      # file name
    doc_title: str
    section: str
    content: str

    @property
    def embed_text(self) -> str:
        # Prefixing title + section gives the embedding the context a bare paragraph lacks.
        return f"Document: {self.doc_title}\nSection: {self.section}\n\n{self.content}"


def chunk_markdown(text: str, source: str) -> list[Chunk]:
    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    doc_title = title_match.group(1).strip() if title_match else Path(source).stem
    body = text[title_match.end():] if title_match else text

    # Split on level-2 headings, keeping the heading text.
    parts = re.split(r"^##\s+(.+)$", body, flags=re.MULTILINE)
    sections: list[tuple[str, str]] = []
    intro = parts[0].strip()
    if intro:
        sections.append(("Overview", intro))
    for i in range(1, len(parts), 2):
        sections.append((parts[i].strip(), parts[i + 1].strip()))

    chunks: list[Chunk] = []
    for section, content in sections:
        if not content:
            continue
        for piece in _split_long(content):
            chunks.append(Chunk(source, doc_title, section, piece))
    return chunks


def _split_long(content: str) -> list[str]:
    if len(content) <= MAX_CHARS:
        return [content]
    pieces, current = [], ""
    for para in re.split(r"\n\s*\n", content):
        if current and len(current) + len(para) + 2 > MAX_CHARS:
            pieces.append(current.strip())
            current = ""
        current += para + "\n\n"
    if current.strip():
        pieces.append(current.strip())
    return pieces


def load_chunks(docs_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        chunks.extend(chunk_markdown(path.read_text(encoding="utf-8"), path.name))
    return chunks
