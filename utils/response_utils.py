"""Shared Gemini / LangChain response text normalization helpers."""

from __future__ import annotations

from typing import Any


def fetch_response_text(response: Any, *, strip: bool = True) -> str:
    """
    Safely extract plain text from any LangChain / Gemini response or `.content` payload.
    Handles:
      - plain `str`
      - empty `None` / `[]` without raising IndexError
      - list of strings or dict blocks (`[{'type': 'text', 'text': '...'}]`, skipping `'thinking'`/`'extras'`)

    Pass `strip=False` when normalizing partial streaming chunks so token spacing is preserved.
    """
    content = getattr(response, "content", response)
    if content is None:
        return ""
    if isinstance(content, str):
        return content.strip() if strip else content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                if block.strip() if strip else block:
                    parts.append(block)
            elif isinstance(block, dict):
                # Prefer explicit text blocks; skip pure reasoning/thinking blocks
                block_type = block.get("type")
                if block_type == "text" or (block_type is None and "text" in block):
                    raw_text = str(block.get("text", ""))
                    text_val = raw_text.strip() if strip else raw_text
                    if text_val:
                        parts.append(text_val)
        joined = ("\n" if strip else "").join(parts)
        return joined.strip() if strip else joined
    text = str(content)
    return text.strip() if strip else text
