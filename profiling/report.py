"""Pretty-print to stdout; persist Markdown + JSON artifacts to disk."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .runner import Measurement


def render_table(results: List[Measurement]) -> str:
    """Plain-ASCII table for terminal output."""
    header = ("Algorithm", "N", "mean (ms)", "std (ms)",
              "t/N (ns)", "t/(N*lg N) (ns)", "t/N^2 (ns)", "samples")
    rows = [header]
    for r in results:
        rows.append((
            r.algorithm,
            f"{r.n}",
            f"{r.mean_ms:.4f}",
            f"{r.std_ms:.4f}",
            f"{r.per_n_ns:.2f}",
            f"{r.per_n_log_n_ns:.2f}",
            f"{r.per_n_squared_ns:.4f}",
            f"{r.samples}",
        ))
    widths = [max(len(row[c]) for row in rows) for c in range(len(header))]

    def fmt(row):
        return "  ".join(
            cell.ljust(widths[i]) if i == 0 else cell.rjust(widths[i])
            for i, cell in enumerate(row)
        )

    sep = "  ".join("-" * w for w in widths)
    return "\n".join([fmt(rows[0]), sep] + [fmt(r) for r in rows[1:]])


def _markdown_table(results: List[Measurement]) -> str:
    lines = [
        "| Algorithm | N | mean (ms) | std (ms) | t/N (ns) | t/(N·log₂N) (ns) | t/N² (ns) | samples | inner_iters |",
        "|-----------|---:|----------:|---------:|---------:|-----------------:|----------:|--------:|------------:|",
    ]
    for r in results:
        lines.append(
            f"| {r.algorithm} | {r.n} | {r.mean_ms:.4f} | {r.std_ms:.4f} | "
            f"{r.per_n_ns:.2f} | {r.per_n_log_n_ns:.2f} | {r.per_n_squared_ns:.4f} | "
            f"{r.samples} | {r.inner_iters} |"
        )
    return "\n".join(lines)


def write_report(
    results: List[Measurement],
    narrative: Optional[str],
    output_dir: Path,
    timestamp: Optional[str] = None,
) -> Path:
    """Write Markdown report + raw JSON. Returns the Markdown file path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")

    raw_path = output_dir / f"raw_{ts}.json"
    raw_path.write_text(json.dumps([r.to_dict() for r in results], indent=2))

    md_path = output_dir / f"report_{ts}.md"
    md_lines = [
        f"# Performance Profiler Report — {ts}",
        "",
        "## Raw Measurements",
        "",
        _markdown_table(results),
        "",
        "## AI Analysis",
        "",
        narrative or "_(AI analysis skipped — rerun without `--no-ai` and set `ANTHROPIC_API_KEY`.)_",
        "",
    ]
    md_path.write_text("\n".join(md_lines))
    return md_path
