# 🚀 AgenticSort-Framework

**Repository:** [roye-shechter-ss/AgenticSort-Framework](https://github.com/roye-shechter-ss/AgenticSort-Framework)

---

## 🏆 Competition Declaration
> **The project is submitted for participation in the competition.**


# UniversityC_BusLines — Hybrid C / Python Bus Line Sorter


A hybrid C + Python implementation of a bus-line sorter. The sorting algorithms (bubble and quicksort) are implemented in C using strict pointer arithmetic; Python invokes them through `ctypes` and owns I/O, validation, visualization, testing, and AI-augmented performance profiling.

The C source is preserved unmodified from the original assignment. All extensions live in the Python layer.

---

## Project Layout

```
.
├── sort_bus_lines.c              C sort implementations (bubble + Lomuto quicksort)
├── sort_bus_lines.h              BusLine struct + SortType enum + prototypes
├── sort_bus_lines.so             Compiled shared library (built locally, not committed)
├── main.c                        Original C driver (legacy reference)
│
├── bus_lines_binding.py          ctypes wrapper: BusLine mirror + sort entry points
├── main_wrapper.py               Python replacement for main.c (stdin/stdout, parsing, dispatch)
├── visualizer.py                 Event-stream educational visualizer for both algorithms
├── test_bus_lines.py             pytest suite — 33 tests
├── performance_profiler.py       AI-augmented performance profiler CLI
│
└── profiling/
    ├── __init__.py
    ├── dataset.py                Reproducible random BusLine datasets
    ├── timer.py                  Wall-clock timing (warm-up + adaptive iteration count)
    ├── runner.py                 Orchestrates the (algorithm × N) sweep
    ├── analyst.py                Anthropic API bridge: timings → Markdown analysis
    ├── report.py                 ASCII table renderer + Markdown/JSON artifact writer
    └── results/                  Generated reports (`report_*.md`, `raw_*.json`)
```

`visualize_memory.py` and `visualize_quicksort.py` are the original single-purpose visualizers from Part B; they are superseded by `visualizer.py` and are kept only for the development history.

---

## Prerequisites

- **Operating system**: Linux, macOS, or Windows + **WSL**. The shared library is built as a Linux ELF and will not load on bare Windows Python.
- **Compiler**: `gcc` (or `clang`).
- **Python**: 3.10 or newer.
- **Python packages** (optional, only for the AI profiler):

  ```bash
  pip install pytest anthropic python-dotenv
  ```

  `pytest` is needed for the test suite. `anthropic` and `python-dotenv` are needed only when you run `performance_profiler.py` without `--no-ai`.

---

## Build

From the project root, compile the shared library:

```bash
gcc -shared -fPIC sort_bus_lines.c -o sort_bus_lines.so
```

If the `.so` is missing or stale, every Python entry point that imports `bus_lines_binding` raises a clear `OSError` pointing back at this exact command. You do not have to dig through a cryptic `dlopen` error to figure out what went wrong.

---

## Usage

### CLI sort (Python replacement for `main.c`)

```bash
python3 main_wrapper.py by_name        # bubble sort by .name (lexicographic)
python3 main_wrapper.py by_distance    # quick sort by .distance
python3 main_wrapper.py by_duration    # quick sort by .duration
python3 main_wrapper.py by_frequency   # quick sort by .frequency
```

The wrapper reads `num_lines` (capped at 1,000,000 to prevent allocation-based DoS) and then that many CSV records `name,distance,duration,frequency` from stdin, applies the same validation rules as the original C driver, calls the C sort via ctypes, and prints the result in the original `%s,%d,%d,%d` format.

### Educational visualizer

Pure-Python event-stream simulator that draws ASCII memory diagrams with pointer carets and educational commentary at every comparison and swap:

```bash
python3 visualizer.py bubble           # bubble sort on ["Dan","Alice","Charlie"]
python3 visualizer.py quick            # quick sort on [(Dan,500),(Alice,200),(Charlie,800)]
python3 visualizer.py both             # run both back-to-back
```

The visualizer does not call the compiled library — it is a teaching tool that mirrors the C control flow step-for-step in Python.

### Test suite

```bash
python3 -m pytest test_bus_lines.py -v
```

33 tests covering bubble sort, quick sort (DISTANCE / DURATION / FREQUENCY, edge cases including n=1, already-sorted, reverse-sorted, all-duplicates), `parse_line` (1 happy path + 13 negative cases), and the ctypes boundary safety guard.

### AI performance profiler

```bash
# Once: install the SDK and provide an API key (env or .env file)
pip install anthropic python-dotenv
export ANTHROPIC_API_KEY=sk-ant-...

# Full sweep + LLM analysis
python3 performance_profiler.py

# Timings only, skip the API call
python3 performance_profiler.py --no-ai

# Custom sizes (default: 10 / 100 / 1000 / 10000)
python3 performance_profiler.py --sizes 100 1000 --no-ai
```

Each run writes `profiling/results/report_<timestamp>.md` (Markdown report with timing table and AI narrative) plus `raw_<timestamp>.json` (machine-readable raw measurements).

---

## API Surface

The Python wrappers expose the same names as their C counterparts for a clean one-to-one cross-language mapping:

| Python wrapper | C function | Sorts by | Algorithm |
|---|---|---|---|
| `bus_bubble_sort(arr, n)` | `bus_bubble_sort` (sort_bus_lines.c:14) | `name` (lexicographic) | Bubble sort |
| `bus_quick_sort(arr, n, sort_type)` | `bus_quick_sort` (sort_bus_lines.c:53) | `distance`/`duration`/`frequency` | Quicksort (Lomuto partition) |

`sort_type` is one of the module-level constants `DISTANCE` (`0`), `DURATION` (`1`), `FREQUENCY` (`2`), mirroring the C `SortType` enum.

### Naming-convention note

Earlier revisions of the Python layer exposed `bubble_sort_by_name` and `quick_sort`. As of the final unification pass, all wrappers, the profiling registry (`profiling.runner.ALGORITHMS`), and generated report tables use the canonical C names (`bus_bubble_sort`, `bus_quick_sort`). No backwards-compatible aliases are provided — any external code referencing the old names must be updated.

---

## BusLine ABI

```c
typedef struct BusLine {
    char name[21];      // bytes 0..20  — up to 20 chars + NUL terminator
    int  distance;      // bytes 24..27 (3 bytes of padding to 4-byte align)
    int  duration;      // bytes 28..31
    int  frequency;     // bytes 32..35
} BusLine;              // sizeof(BusLine) == 36 on x86-64 Linux
```

The `ctypes.Structure` mirror in `bus_lines_binding.BusLine` declares fields in the same order; ctypes inserts identical padding so the in-memory layout exactly matches what the C compiler produces. Validation ranges (mirrored from the original C `parse_line`):

| Field | Range |
|---|---|
| `name` | 1–20 chars, `[a-z0-9]` only |
| `distance` | 0–1000 |
| `duration` | 10–100 |
| `frequency` | 1–50 |

---

## Performance Analysis

Empirical results from a full sweep at N ∈ {10, 100, 1000, 10000}, x86-64 / WSL2 Ubuntu, random uniform inputs, generated by `performance_profiler.py`:

| Algorithm        |     N | mean (ms) | std (ms) | t/N (ns) | t/(N·log₂N) (ns) | t/N² (ns) | samples |
|------------------|------:|----------:|---------:|---------:|-----------------:|----------:|--------:|
| bus_bubble_sort  |    10 |    0.0043 |   0.0011 |   429.69 |          129.35  |   42.9693 |       7 |
| bus_bubble_sort  |   100 |    0.0586 |   0.0017 |   585.89 |           88.19  |    5.8589 |       3 |
| bus_bubble_sort  |  1000 |    5.7894 |   0.2866 |  5789.40 |          580.93  |    5.7894 |       4 |
| bus_bubble_sort  | 10000 |  619.1776 |  10.3517 | 61917.76 |         4659.78  |    6.1918 |       3 |
| bus_quick_sort   |    10 |    0.0038 |   0.0006 |   379.54 |          114.25  |   37.9545 |       7 |
| bus_quick_sort   |   100 |    0.0110 |   0.0058 |   110.18 |           16.58  |    1.1018 |       7 |
| bus_quick_sort   |  1000 |    0.1016 |   0.0187 |   101.62 |           10.20  |    0.1016 |       7 |
| bus_quick_sort   | 10000 |    1.6155 |   0.0647 |   161.55 |           12.16  |    0.0162 |       3 |

### AI-Generated Analysis (Summary)

The block below is a representative excerpt from the report produced by `performance_profiler.py`'s LLM analysis pass on the timings above. Full Markdown reports are written to `profiling/results/report_<timestamp>.md` on every run, with the raw measurements stored alongside in `raw_<timestamp>.json`.

**1. Empirical Time Complexity**

- **`bus_bubble_sort` — O(N²).** Justification: the `t/N²` column stays approximately constant (≈ 5.86 ns → 5.79 ns → 6.19 ns) across N ∈ {100, 1000, 10000}. That stability is the empirical fingerprint of N²-bounded work per element. The anomalous 42.97 ns reading at N=10 reflects ctypes call overhead dominating the actual sort work, not a complexity deviation.
- **`bus_quick_sort` — O(N log N).** Justification: the `t/(N·log₂N)` column stays approximately constant (≈ 16.58 ns → 10.20 ns → 12.16 ns) across N ∈ {100, 1000, 10000}. The small downward drift between N=100 and N=1000 is consistent with constant-factor amortisation as the array grows large enough to mask per-call overhead. The 114.25 ns N=10 reading is again call-overhead bound.

**2. Algorithm Comparison**

At the largest N tested, `bus_quick_sort` (1.62 ms) is **~383× faster** than `bus_bubble_sort` (619.18 ms). The cross-over sits around **N ≈ 100**, where quicksort is already ~5× ahead despite the per-call overhead floor. The gap compounds with N exactly as theory predicts:

| N        | bubble / quick ratio |
|---------:|---------------------:|
|     100  |                  ~5× |
|    1000  |                 ~57× |
|   10000  |                ~383× |

**3. C Implementation: Why the Memory Decisions Matter**

Both routines operate purely via pointer arithmetic on a contiguous `(BusLine *)` buffer rather than array indexing — which is precisely why pre-allocating one ctypes array and handing the C code two pointers (`start`, `end`) is the natural shape of the API. The bubble sort's inner-loop bound `p < end - i` (sort_bus_lines.c:17) shrinks each pass as the largest unsorted element bubbles into its final slot, halving the constant factor. The Lomuto partition (sort_bus_lines.c:27–51) initialises `i = start - 1` as a one-before-range sentinel — a pointer value that is legal to *compute* under C's pointer-arithmetic rules but illegal to *dereference*; the `if (i < start)` guards on lines 40 and 46 enforce that invariant. Both algorithms are cache-friendly: contiguous storage plus a linear scan pattern means each cache line is fully consumed before the next is fetched.

**4. Caveats and Threats to Validity**

- **Random uniform input only.** Lomuto-partition quicksort with pivot = end degrades to O(N²) on sorted or reverse-sorted input. Correctness on that adversarial case is covered by `test_quick_sort_by_distance_reverse_sorted`, but worst-case *timing* is not measured by the default sweep.
- **ctypes call-overhead floor.** A fixed ~3–5 µs cost per Python→C boundary call dominates at N=10 and is the reason both algorithms report similar times in that bucket. The empirical complexity signal becomes reliable from N ≈ 100 onward.
- **Hot-cache bias.** Each timed sample reuses a pre-allocated buffer that is hot in cache after the warm-up pass; first-touch performance on a cold cache would be slightly slower for the larger N buckets.

---

## Security & Validation

The Python layer adds several safety guarantees beyond the original C:

- **Allocation DoS guard**: `main_wrapper.MAX_NUM_LINES` and `profiling.dataset.MAX_DATASET_SIZE` cap user/profiler-controlled allocation at 1,000,000 elements (~36 MB).
- **ctypes boundary validation**: `bus_lines_binding._validate_buffer` rejects negative `n`, non-integer `n`, single structs passed as arrays, and any `n > len(buffer)` *before* the C library is called. The silent OOB read/write hole inherent in raw ctypes call sites is closed at the Python boundary.
- **Side-effect-free imports**: `profiling.analyst` does not call `load_dotenv()` at module scope; the call is deferred to `analyze()` so importing the module never mutates `os.environ`.
- **API resilience**: the Anthropic client is constructed with `timeout=60.0` and `max_retries=3`, so transient 429/5xx responses are retried with exponential backoff and a stuck connection cannot hang the CLI indefinitely.
- **Build-failure clarity**: if `sort_bus_lines.so` is missing, every Python entry point raises an `OSError` whose message includes the exact `gcc` command to regenerate it.

---

## Development workflow

python3 -m pytest test_bus_lines.py -v

# Smoke-test the profiler without spending API tokens
python3 performance_profiler.py --no-ai --sizes 10 100 1000
```
```bash
# Rebuild the C library after any sort_bus_lines.c change
gcc -shared -fPIC sort_bus_lines.c -o sort_bus_lines.so

# Run the tests
