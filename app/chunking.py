from __future__ import annotations

import re

_SENT = re.compile(r"(?<=[.!?])\s+")


def _pieces(text: str, max_chars: int) -> list[str]:
    """Absätze, zu lange Absätze in Sätze, zu lange Sätze hart geteilt."""
    out: list[str] = []
    for para in re.split(r"\n", text):
        para = para.strip()
        if not para:
            continue
        if len(para) <= max_chars:
            out.append(para)
            continue
        for s in _SENT.split(para):
            s = s.strip()
            while len(s) > max_chars:
                out.append(s[:max_chars])
                s = s[max_chars:]
            if s:
                out.append(s)
    return out


def chunk_text(text: str, tokens: int = 800, overlap: int = 100, max_chunks: int = 8) -> list[str]:
    max_chars = tokens * 4
    ov_chars = overlap * 4
    pieces = _pieces(text, max_chars)
    chunks: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for p in pieces:
        if cur and cur_len + len(p) + 1 > max_chars:
            chunks.append("\n".join(cur))
            if len(chunks) >= max_chunks:
                return chunks
            tail: list[str] = []
            tl = 0
            for q in reversed(cur):
                if tl + len(q) > ov_chars:
                    break
                tail.insert(0, q)
                tl += len(q) + 1
            cur, cur_len = tail, tl
        cur.append(p)
        cur_len += len(p) + 1
    if cur and len(chunks) < max_chunks:
        chunks.append("\n".join(cur))
    return chunks
