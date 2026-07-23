"""Paragraph-aware chunker.

Deliberately dependency-light for Phase 1 (PRD 10 lists unstructured.io as
the eventual ingestion library for docx/PDF - the extraction step upstream
of this function is where that would plug in). This module only handles
splitting already-extracted plain text into overlapping, token-budgeted
chunks; swapping the extractor later doesn't touch this code.

Token counts are approximated via a words * 1.3 heuristic rather than a
real tokenizer, which is good enough for chunk-sizing purposes and keeps
the dependency list small.
"""

from dataclasses import dataclass

_WORDS_PER_TOKEN = 1 / 0.75  # ~0.75 tokens per word, inverted


def _approx_tokens(text: str) -> int:
    return max(1, int(len(text.split()) * (1 / _WORDS_PER_TOKEN) + 0.5))


@dataclass
class Chunk:
    index: int
    text: str
    approx_tokens: int


def chunk_text(text: str, *, max_tokens: int = 500, overlap_tokens: int = 50) -> list[Chunk]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    chunks: list[Chunk] = []
    current: list[str] = []
    current_tokens = 0

    def flush() -> str | None:
        if not current:
            return None
        return "\n\n".join(current)

    for para in paragraphs:
        para_tokens = _approx_tokens(para)

        if current_tokens + para_tokens > max_tokens and current:
            joined = flush()
            assert joined is not None
            chunks.append(Chunk(index=len(chunks), text=joined, approx_tokens=current_tokens))

            # carry overlap forward from the tail of the previous chunk
            overlap: list[str] = []
            overlap_count = 0
            for prev_para in reversed(current):
                t = _approx_tokens(prev_para)
                if overlap_count + t > overlap_tokens:
                    break
                overlap.insert(0, prev_para)
                overlap_count += t
            current = overlap
            current_tokens = overlap_count

        current.append(para)
        current_tokens += para_tokens

    joined = flush()
    if joined:
        chunks.append(Chunk(index=len(chunks), text=joined, approx_tokens=current_tokens))

    return chunks
