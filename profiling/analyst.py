"""LLM bridge: builds a prompt from measurements + C source, returns Markdown narrative."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from .runner import Measurement


def _load_env_if_available() -> None:
    """Best-effort .env load. Called from analyze() so importing this module is side-effect free."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return  # dotenv is optional — env vars from the shell still work
    load_dotenv()

DEFAULT_MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """You are a senior systems-programming instructor analyzing empirical timing data \
from two C sort routines instrumented via Python ctypes. Your job is to produce a clear, accurate, \
pedagogically strong written analysis.

Ground every claim in the data and the source provided. Do not invent measurements. When making \
complexity claims, point to the specific ratio column that supports them. When discussing memory \
layout or pointer usage, cite line ranges in the C source. Output GitHub-flavored Markdown with \
the section headers requested below. No preamble, no closing pleasantries."""

REPORT_STRUCTURE = """Use exactly these top-level sections, in this order:

## 1. Empirical Time Complexity
For each algorithm, state the observed Big-O and justify by which ratio column \
(time/N, time/(N·log2 N), time/N^2) is approximately constant across the N values.

## 2. Algorithm Comparison
Compare bus_bubble_sort and bus_quick_sort head-to-head. Crossover behaviour, where one wins, \
and the magnitude of the gap at the largest N tested.

## 3. C Implementation: Memory and Pointer Decisions
Explain the concrete choices in the C source: pointer arithmetic over array indexing, \
partition's `i = start - 1` OOB sentinel, bus_bubble_sort's `end - i` shrinking inner bound, \
and any other decisions affecting correctness or cache behaviour. Cite source line ranges.

## 4. Caveats and Threats to Validity
Note factors that could distort these measurements: data distribution, ctypes call overhead, \
cache effects, repetition strategy. Keep this section honest and short."""


def _format_results_table(results: List[Measurement]) -> str:
    lines = [
        "| Algorithm | N | mean (ms) | std (ms) | time/N (ns) | time/(N*log2 N) (ns) | time/N^2 (ns) | samples | inner_iters |",
        "|-----------|---:|----------:|---------:|------------:|--------------------:|-------------:|--------:|-----------:|",
    ]
    for r in results:
        lines.append(
            f"| {r.algorithm} | {r.n} | {r.mean_ms:.4f} | {r.std_ms:.4f} | "
            f"{r.per_n_ns:.2f} | {r.per_n_log_n_ns:.2f} | {r.per_n_squared_ns:.4f} | "
            f"{r.samples} | {r.inner_iters} |"
        )
    return "\n".join(lines)


def _load_c_source(repo_root: Path) -> str:
    pieces = []
    for name in ("sort_bus_lines.h", "sort_bus_lines.c"):
        p = repo_root / name
        if p.exists():
            pieces.append(f"// === {name} ===\n{p.read_text()}")
    return "\n\n".join(pieces) or "(C source files not found)"


def analyze(
    results: List[Measurement],
    repo_root: Path,
    *,
    model: str = DEFAULT_MODEL,
    api_key: Optional[str] = None,
    max_tokens: int = 2048,
) -> str:
    """Call the Anthropic API and return a Markdown analysis. Raises on failure."""
    try:
        import anthropic
    except ImportError as e:
        raise RuntimeError(
            "anthropic SDK not installed in this Python environment. "
            "Install with:  pip install anthropic"
        ) from e

    _load_env_if_available()

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Export it, pass --api-key, or run with --no-ai."
        )

    # timeout=60s prevents the CLI from hanging on a stuck connection;
    # max_retries=3 handles transient 429/5xx with the SDK's built-in exponential backoff.
    client = anthropic.Anthropic(
        api_key=key,
        timeout=60.0,
        max_retries=3,
    )
    c_source = _load_c_source(repo_root)
    timings_md = _format_results_table(results)

    # Static blocks (system prompt, C source, report structure) are cache-tagged so
    # re-runs read them from prompt cache; only the timings table varies per run.
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=[
            {"type": "text", "text": SYSTEM_PROMPT},
            {
                "type": "text",
                "text": "C source under analysis:\n\n```c\n" + c_source + "\n```",
                "cache_control": {"type": "ephemeral"},
            },
            {
                "type": "text",
                "text": REPORT_STRUCTURE,
                "cache_control": {"type": "ephemeral"},
            },
        ],
        messages=[
            {
                "role": "user",
                "content": (
                    "Empirical timing measurements from this run "
                    "(BASE_ADDR / sizeof(BusLine) etc. as defined in the source):\n\n"
                    + timings_md
                    + "\n\nWrite the analysis report now."
                ),
            }
        ],
    )

    return "".join(block.text for block in response.content if block.type == "text")
