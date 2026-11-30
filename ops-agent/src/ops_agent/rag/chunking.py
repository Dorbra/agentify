"""Split markdown runbooks into short chunks before embedding."""

from __future__ import annotations

import re

from langchain_core.documents import Document

_HEADING = re.compile(r"^(#{1,3} .+)$", re.M)


def chunk_markdown(text: str, source: str, max_chars: int = 800, overlap: int = 80) -> list[Document]:
    """Split on headings, then pack each section into max_chars windows."""
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200")
    sections = _split_sections(text)
    documents: list[Document] = []
    for heading, body in sections:
        window = body.strip()
        if not window:
            continue
        start = 0
        part = 0
        while start < len(window):
            piece = window[start : start + max_chars].strip()
            if piece:
                documents.append(
                    Document(
                        page_content=f"{heading}\n{piece}".strip(),
                        metadata={"source": source, "heading": heading, "part": part},
                    )
                )
                part += 1
            if start + max_chars >= len(window):
                break
            start += max_chars - overlap
    return documents


def _split_sections(text: str) -> list[tuple[str, str]]:
    matches = list(_HEADING.finditer(text))
    if not matches:
        return [("Runbook", text)]
    sections: list[tuple[str, str]] = []
    if matches[0].start() > 0:
        preamble = text[: matches[0].start()]
        if preamble.strip():
            sections.append(("Runbook", preamble))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        heading = match.group(1).lstrip("#").strip()
        sections.append((heading, text[match.end() : end]))
    return sections
