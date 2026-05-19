"""Reproducible random-BusLine dataset generation for profiling."""
from __future__ import annotations

import random
import string

from bus_lines_binding import BusLine

NAME_CHARS = string.ascii_lowercase + string.digits
MAX_DATASET_SIZE = 1_000_000   # DoS guard: cap allocation at ~36 MB per dataset.


def make_dataset(n: int, seed: int):
    """Return a freshly allocated `(BusLine * n)()` filled with deterministic random data.

    All fields obey the validation ranges enforced by main_wrapper.parse_line, so the
    resulting buffer is indistinguishable from one parsed from valid user input.
    """
    if not isinstance(n, int):
        raise TypeError(f"n must be int, got {type(n).__name__}")
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n > MAX_DATASET_SIZE:
        raise ValueError(
            f"n={n} exceeds MAX_DATASET_SIZE={MAX_DATASET_SIZE}"
        )
    rng = random.Random(seed)
    arr = (BusLine * n)()
    for i in range(n):
        name_len = rng.randint(1, 20)
        name = "".join(rng.choices(NAME_CHARS, k=name_len))
        arr[i].name = name.encode("ascii")
        arr[i].distance = rng.randint(0, 1000)
        arr[i].duration = rng.randint(10, 100)
        arr[i].frequency = rng.randint(1, 50)
    return arr
