"""Wall-clock timing with warm-up and adaptive inner-iteration calibration."""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from time import perf_counter
from typing import Callable, List

MAX_INNER_ITERS = 100_000


@dataclass
class TimingResult:
    samples_s: List[float] = field(default_factory=list)
    mean_s: float = 0.0
    std_s: float = 0.0
    inner_iters: int = 1


def timeit(
    setup: Callable[[], object],
    work: Callable[[object], None],
    *,
    target_ms: float = 100.0,
    min_samples: int = 3,
    max_samples: int = 7,
    stable_cv: float = 0.05,
) -> TimingResult:
    """Measure mean wall time of `work(x)` where `x = setup()` is fresh each call.

    `setup` is called outside the timed region — use it to produce a fresh unsorted
    buffer per inner iteration so that algorithms with input-sensitive behaviour
    (e.g. bubble sort's O(N) best case on sorted data) are measured fairly.

    Adapts `inner_iters` so each sample takes >= target_ms (capped at MAX_INNER_ITERS).
    Stops early once `min_samples` samples are in and the coefficient of variation
    falls below `stable_cv`.
    """
    work(setup())  # untimed warm-up

    inner_iters = 1
    while True:
        prep = [setup() for _ in range(inner_iters)]
        t0 = perf_counter()
        for x in prep:
            work(x)
        elapsed = perf_counter() - t0
        if elapsed * 1000 >= target_ms or inner_iters >= MAX_INNER_ITERS:
            break
        if elapsed > 0:
            scale = (target_ms / 1000.0) / elapsed
            inner_iters = min(MAX_INNER_ITERS, max(inner_iters + 1, int(inner_iters * scale) + 1))
        else:
            inner_iters = min(MAX_INNER_ITERS, inner_iters * 10)

    samples: List[float] = []
    for _ in range(max_samples):
        prep = [setup() for _ in range(inner_iters)]
        t0 = perf_counter()
        for x in prep:
            work(x)
        elapsed = perf_counter() - t0
        samples.append(elapsed / inner_iters)
        if len(samples) >= min_samples and statistics.mean(samples) > 0:
            cv = statistics.stdev(samples) / statistics.mean(samples)
            if cv < stable_cv:
                break

    mean = statistics.mean(samples)
    std = statistics.stdev(samples) if len(samples) > 1 else 0.0
    return TimingResult(samples_s=samples, mean_s=mean, std_s=std, inner_iters=inner_iters)
