"""CLI entry point — runs the timing sweep, optionally calls the LLM, writes the report."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from profiling.report import render_table, write_report
from profiling.runner import run_profile

DEFAULT_SIZES = [10, 100, 1000, 10000]


def _progress(algo: str, n: int) -> None:
    print(f"[profiling] timing {algo:<12} N={n:>6} ...", flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="AI Performance Profiler for bus_bubble_sort and bus_quick_sort."
    )
    parser.add_argument("--sizes", type=int, nargs="+", default=DEFAULT_SIZES,
                        help=f"Dataset sizes to time (default: {DEFAULT_SIZES})")
    parser.add_argument("--seed", type=int, default=42,
                        help="RNG seed (default 42, reproducible across runs)")
    parser.add_argument("--target-ms", type=float, default=100.0,
                        help="Minimum wall time per timing sample (default 100ms)")
    parser.add_argument("--no-ai", action="store_true",
                        help="Skip the LLM analysis; produce timing table + JSON only")
    parser.add_argument("--model", default="claude-sonnet-4-6",
                        help="Anthropic model id (default claude-sonnet-4-6)")
    parser.add_argument("--api-key", default=None,
                        help="Override ANTHROPIC_API_KEY")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(__file__).parent / "profiling" / "results",
                        help="Where to write report_*.md and raw_*.json")
    args = parser.parse_args(argv)

    print("=== AI Performance Profiler ===")
    print(f"sizes        = {args.sizes}")
    print(f"seed         = {args.seed}")
    print(f"target_ms    = {args.target_ms}")
    print(f"ai_analysis  = {'OFF (--no-ai)' if args.no_ai else 'ON  (model=' + args.model + ')'}")
    print()

    t0 = time.perf_counter()
    results = run_profile(
        sizes=args.sizes,
        seed=args.seed,
        target_ms=args.target_ms,
        progress=_progress,
    )
    sweep_s = time.perf_counter() - t0
    print()
    print(f"[profiling] sweep done in {sweep_s:.1f}s")
    print()
    print(render_table(results))
    print()

    narrative = None
    if not args.no_ai:
        print("[analyst] calling Anthropic API ...", flush=True)
        try:
            from profiling.analyst import analyze
            t_ai = time.perf_counter()
            narrative = analyze(
                results,
                repo_root=Path(__file__).parent,
                model=args.model,
                api_key=args.api_key,
            )
            print(f"[analyst] narrative received in {time.perf_counter() - t_ai:.1f}s")
            print()
            print("--- AI Analysis ---")
            print(narrative)
            print("-------------------")
        except Exception as e:
            print(f"[analyst] FAILED: {e}", file=sys.stderr)
            print("[analyst] continuing with timing-only report", file=sys.stderr)

    md_path = write_report(results, narrative, args.output_dir)
    print()
    print(f"[report] saved {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
