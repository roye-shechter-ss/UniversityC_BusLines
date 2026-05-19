"""Orchestrator: times every (algorithm, N) cell and returns Measurement records."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional

from bus_lines_binding import DISTANCE, bus_bubble_sort, bus_quick_sort

from .dataset import make_dataset
from .timer import timeit


@dataclass
class Measurement:
    algorithm: str
    n: int
    mean_s: float
    std_s: float
    inner_iters: int
    samples: int

    @property
    def mean_ms(self) -> float:
        return self.mean_s * 1000

    @property
    def std_ms(self) -> float:
        return self.std_s * 1000

    @property
    def per_n_ns(self) -> float:
        return self.mean_s * 1e9 / self.n if self.n else float("nan")

    @property
    def per_n_log_n_ns(self) -> float:
        if self.n <= 1:
            return float("nan")
        return self.mean_s * 1e9 / (self.n * math.log2(self.n))

    @property
    def per_n_squared_ns(self) -> float:
        return self.mean_s * 1e9 / (self.n * self.n) if self.n else float("nan")

    def to_dict(self) -> Dict:
        d = asdict(self)
        d.update({
            "mean_ms": self.mean_ms,
            "std_ms": self.std_ms,
            "per_n_ns": self.per_n_ns,
            "per_n_log_n_ns": self.per_n_log_n_ns,
            "per_n_squared_ns": self.per_n_squared_ns,
        })
        return d


ALGORITHMS: Dict[str, Callable] = {
    "bus_bubble_sort": lambda arr, n: bus_bubble_sort(arr, n),
    "bus_quick_sort":  lambda arr, n: bus_quick_sort(arr, n, DISTANCE),
}


def run_profile(
    sizes: List[int],
    seed: int = 42,
    target_ms: float = 100.0,
    progress: Optional[Callable[[str, int], None]] = None,
    algorithms: Optional[Dict[str, Callable]] = None,
) -> List[Measurement]:
    """Time every (algorithm, N) cell. Same seed across algorithms → identical data → fair comparison."""
    algos = algorithms if algorithms is not None else ALGORITHMS
    results: List[Measurement] = []
    for algo_name, sort_fn in algos.items():
        for n in sizes:
            if progress:
                progress(algo_name, n)

            cell_seed = seed ^ (n * 7919)

            def setup(_n=n, _s=cell_seed):
                return make_dataset(_n, seed=_s)

            def work(arr, _fn=sort_fn, _n=n):
                _fn(arr, _n)

            timing = timeit(setup, work, target_ms=target_ms)
            results.append(Measurement(
                algorithm=algo_name,
                n=n,
                mean_s=timing.mean_s,
                std_s=timing.std_s,
                inner_iters=timing.inner_iters,
                samples=len(timing.samples_s),
            ))
    return results
