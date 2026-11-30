"""A labeled estimate of token count. Not the model's tokenizer."""

from __future__ import annotations


def approx_tokens(text: str) -> int:
    """English is often near 4 characters per token. This is a planning estimate."""
    return max(1, (len(text) + 3) // 4)


def main() -> None:
    short = "What is the CI status of langchain-ai/langgraph?"
    long = "log line\n" * 200
    print(f"estimate short={approx_tokens(short)} chars={len(short)}")
    print(f"estimate long={approx_tokens(long)} chars={len(long)}")
    print("These numbers are an estimate, not a tokenizer count.")


if __name__ == "__main__":
    main()
