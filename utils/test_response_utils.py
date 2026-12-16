"""Deterministic unit tests for utils.response_utils.fetch_response_text."""

from types import SimpleNamespace

from utils.response_utils import fetch_response_text


def test_handles_plain_strings_and_none_and_empty_lists() -> None:
    assert fetch_response_text(None) == ""
    assert fetch_response_text(SimpleNamespace(content=None)) == ""
    assert fetch_response_text(SimpleNamespace(content=[])) == ""
    assert fetch_response_text(SimpleNamespace(content="  hello world  ")) == "hello world"
    assert fetch_response_text("  direct string  ") == "direct string"


def test_handles_gemini_block_lists_and_skips_thinking_blocks() -> None:
    payload = SimpleNamespace(
        content=[
            {"type": "thinking", "thinking": "internal scratchpad"},
            {"type": "text", "text": "  First line  ", "extras": {"signature": "sig123"}},
            {"text": "Second line"},
            {"type": "tool_use", "name": "calc"},
            "  Trailing str  ",
        ]
    )
    assert fetch_response_text(payload) == "First line\nSecond line\n  Trailing str"


def test_streaming_strip_false_preserves_whitespace_tokens() -> None:
    chunk_a = SimpleNamespace(content=[{"type": "text", "text": "Hello "}])
    chunk_b = SimpleNamespace(content="world!")
    chunk_empty = SimpleNamespace(content=[{"type": "thinking", "thinking": "..."}])
    assert fetch_response_text(chunk_a, strip=False) + fetch_response_text(chunk_b, strip=False) == "Hello world!"
    assert fetch_response_text(chunk_empty, strip=False) == ""
