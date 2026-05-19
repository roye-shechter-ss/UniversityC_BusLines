"""Unified educational visualizer for bus_bubble_sort and bus_quick_sort.

Architecture: tracers (per algorithm) yield Events; the renderer + narrator
consume them. Adding a new algorithm = adding a new tracer; the rendering
and pedagogy stay shared.

Run:  python3 visualizer.py [bubble | quick | both]   (default: both)

Does NOT call sort_bus_lines.so. Does NOT modify any C file.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Iterator, Optional


# ============================================================================
# 1) MEMORY MODEL — owns simulated addresses, struct stride, and the array.
# ============================================================================

BASE_ADDR = 0x1000
STRIDE = 0x40  # illustrative sizeof(BusLine)


class MemoryModel:
    def __init__(self, records):
        self.cells = [list(r) for r in records]   # each cell: [name, distance]
        self.n = len(self.cells)

    def addr(self, idx: int) -> int:
        return BASE_ADDR + idx * STRIDE

    def swap(self, a: int, b: int) -> None:
        self.cells[a], self.cells[b] = self.cells[b], self.cells[a]


# ============================================================================
# 2) EVENT — the single interface between algorithm tracers and rendering.
# ============================================================================

@dataclass
class Event:
    kind: str
    pointers: dict = field(default_factory=dict)   # label -> cell index (or None)
    range_: Optional[tuple] = None                 # (start_idx, end_idx)
    note_key: str = ""
    extras: dict = field(default_factory=dict)
    depth: int = 0
    show_diagram: bool = False


# ============================================================================
# 3) RENDERER — pure ASCII; knows nothing about which algorithm produced events.
# ============================================================================

CELL_W = 11
ARR_PREFIX = "       "
CELL_SEP = "   "
CELL_STRIDE = CELL_W + len(CELL_SEP)
POINTER_DRAW_ORDER = ("start", "end", "pivot", "i", "j", "j+1", "p", "p+1")


def _addr_row(m: MemoryModel) -> str:
    return ARR_PREFIX + CELL_SEP.join(
        f"0x{m.addr(i):04X}".center(CELL_W) for i in range(m.n)
    )


def _border(m: MemoryModel) -> str:
    return ARR_PREFIX + CELL_SEP.join(["+---------+"] * m.n)


def _name_row(m: MemoryModel) -> str:
    return ARR_PREFIX + CELL_SEP.join(f"| {c[0]:^7} |" for c in m.cells)


def _dist_row(m: MemoryModel) -> str:
    return ARR_PREFIX + CELL_SEP.join(f"|{('d=' + str(c[1])):^9}|" for c in m.cells)


def _caret(label: str, idx, n: int) -> Optional[str]:
    if idx is None or idx < 0 or idx >= n:
        return None
    width = len(ARR_PREFIX) + CELL_STRIDE * n
    chars = [" "] * width
    col = len(ARR_PREFIX) + idx * CELL_STRIDE + CELL_W // 2
    chars[col] = "^"
    return "".join(chars).rstrip() + f"   {label}"


def _range_bracket(start_idx, end_idx, n) -> Optional[str]:
    if (start_idx is None or end_idx is None
            or start_idx > end_idx or start_idx < 0 or end_idx >= n):
        return None
    width = len(ARR_PREFIX) + CELL_STRIDE * n
    chars = [" "] * width
    s = len(ARR_PREFIX) + start_idx * CELL_STRIDE + CELL_W // 2
    e = len(ARR_PREFIX) + end_idx * CELL_STRIDE + CELL_W // 2
    if s == e:
        chars[s] = "|"
    else:
        chars[s] = "["
        chars[e] = "]"
        for c in range(s + 1, e):
            chars[c] = "-"
    return "".join(chars).rstrip() + "   active range"


def render_diagram(model: MemoryModel, event: Event, indent: str = "") -> None:
    def emit(s):
        if s is not None:
            print(indent + s)

    show_distance = event.extras.get("show_distance", False)
    emit(_addr_row(model))
    emit(_border(model))
    emit(_name_row(model))
    if show_distance:
        emit(_dist_row(model))
    emit(_border(model))
    if event.range_:
        emit(_range_bracket(event.range_[0], event.range_[1], model.n))
    for label in POINTER_DRAW_ORDER:
        if label in event.pointers:
            emit(_caret(label, event.pointers[label], model.n))


# ============================================================================
# 4) NARRATOR — one lookup table holds all "why is this pointer move valid?"
#    explanations. Edit pedagogy here; tracers never touch prose.
# ============================================================================

NOTES = {
    "INIT_BUBBLE": (
        "Initial state. start and end pin the range; n = end - start + 1 = {n}. "
        "Pointer subtraction yields an element count because the compiler divides "
        "the raw byte distance by sizeof(BusLine) = 0x{stride:X}."
    ),
    "INIT_QUICK": (
        "Initial state. The Lomuto partition will pivot on the rightmost cell "
        "of each recursive subrange. start, end, pivot, i, j are all BusLine* "
        "in the C source — pointer arithmetic, not array indices."
    ),
    "ENTER_PASS": (
        "Outer pass i={i_counter} (counter — NOT a pointer). The inner loop's "
        "upper bound shrinks to (end - i) because the last {i_counter} element(s) "
        "are already in their final sorted slots at the right of the array."
    ),
    "COMPARE_BUBBLE": (
        "strcmp(j->name=\"{name_j}\", (j+1)->name=\"{name_jp1}\") — adjacent-pair "
        "comparison. The C source calls these pointers `p` and `p+1`; conceptually "
        "they are j and j+1."
    ),
    "SWAP_P": (
        "strcmp > 0, so swap *j and *(j+1). The pointers themselves do NOT move — "
        "only the {stride_dec} bytes (one BusLine) at 0x{addr_j:04X} are exchanged "
        "with the bytes at 0x{addr_jp1:04X}."
    ),
    "NO_SWAP_BUBBLE": "strcmp <= 0; pair is already in order, no swap.",
    "ADVANCE_J_BUBBLE": (
        "j++  →  j advances from 0x{from_addr:04X} to 0x{to_addr:04X}. "
        "The compiler scales the +1 by sizeof(BusLine) = 0x{stride:X} bytes, "
        "so j lands on the NEXT WHOLE STRUCT, not the next byte."
    ),
    "END_PASS": (
        "End of pass {i_counter}: the largest unsorted element has bubbled "
        "to arr[{landed_idx}], so next pass's inner bound shrinks by one."
    ),
    "ENTER_QUICK": (
        "Entering quick_sort on arr[{start}..{end}] ({start_addr}..{end_addr}). "
        "If start < end, partition then recurse on each side."
    ),
    "BASE_CASE": (
        "Base case: start >= end. The range is empty or a single cell, already "
        "trivially sorted. Return without recursing."
    ),
    "ENTER_PARTITION": (
        "partition(): pivot = end, i = start - 1. The j loop will scan "
        "[start, end), comparing each arr[j] to the pivot."
    ),
    "INIT_PIVOT_I": (
        "pivot points at arr[{end}] (0x{pivot_addr:04X}) holding \"{pivot_name}\" "
        "(distance={pivot_val}). i = start - 1 = conceptual 0x{i_oob_addr:04X} — "
        "a one-before-start pointer. C permits computing this address but NOT "
        "dereferencing it; the guard `if (i < start)` keeps us safe."
    ),
    "COMPARE_QUICK": (
        "Compare arr[j={j}].distance ({val_j}) to pivot.distance ({val_pivot}). "
        "Note j is compared to the FIXED pivot, not to j+1 — that is the key "
        "structural difference from bubble_sort."
    ),
    "I_FROM_OOB": (
        "Cond TRUE and i was OOB; promote i = start = arr[{i}] (0x{i_addr:04X}). "
        "This is the `if (i < start) i = start;` branch — it avoids the illegal "
        "dereference of (start - 1)."
    ),
    "I_ADVANCE": (
        "Cond TRUE; i++ advances i from 0x{from_addr:04X} to 0x{to_addr:04X} "
        "(+0x{stride:X} bytes = sizeof(BusLine), i.e. one struct, not one byte). "
        "i now sits at the boundary of the <=pivot region."
    ),
    "SWAP_J": (
        "Swap *i and *j: exchange the BusLine bytes at 0x{addr_i:04X} and "
        "0x{addr_j:04X}. Afterwards every cell in [start..i] holds a value "
        "<= pivot, every cell in (i..j] holds a value > pivot."
    ),
    "SWAP_J_NOOP": (
        "i == j; the swap exchanges a cell with itself — no observable effect, "
        "but the C code still does it (uniform code path)."
    ),
    "NO_SWAP_QUICK": (
        "Cond FALSE; arr[j] stays in the > pivot region, and i does NOT advance. "
        "Only j moves on the next iteration."
    ),
    "ADVANCE_J_QUICK": (
        "j++  →  j advances from 0x{from_addr:04X} to 0x{to_addr:04X} "
        "(+0x{stride:X} bytes = sizeof(BusLine)). j always moves; i moves only "
        "when the comparison favors it."
    ),
    "FINAL_I_FROM_OOB": (
        "j-loop done. i was OOB for the entire loop (every element was > pivot); "
        "promote i = start = arr[{i}] so the upcoming pivot swap places the pivot "
        "at the leftmost slot."
    ),
    "FINAL_I_ADVANCE": (
        "j-loop done. i++ gives i = arr[{i}] (0x{i_addr:04X}) — the slot where "
        "the pivot's value belongs."
    ),
    "PIVOT_PLACE": (
        "Drop the pivot into its sorted slot: swap arr[i={i}] with pivot "
        "arr[end={end}]. The pivot value now sits at 0x{i_addr:04X} with "
        "<= pivot to its left and > pivot to its right."
    ),
    "PIVOT_PLACE_NOOP": (
        "i == end; the pivot was already in its final slot, swap is a no-op."
    ),
    "LEAVE_PARTITION": (
        "partition() returns pivot pointer p = arr[{p}] (0x{p_addr:04X}). "
        "The two recursive calls will work on STRICTLY SMALLER subranges, "
        "[start, p-1] and [p+1, end], so termination is guaranteed."
    ),
    "RECURSE_LEFT":  "Recurse LEFT on arr[{start}..{end}] (the <= pivot half).",
    "RECURSE_RIGHT": "Recurse RIGHT on arr[{start}..{end}] (the > pivot half).",
    "DONE": "Sorting complete. start and end still point to the original cells; only the bytes between them have been rearranged.",
}


def narrate(event: Event, indent: str = "") -> None:
    template = NOTES.get(event.note_key)
    if not template:
        return
    try:
        text = template.format(**event.extras)
    except KeyError as missing:
        text = f"{template}  [missing key: {missing}]"
    for line in _wrap(text, width=78 - len(indent) - 3):
        print(indent + "// " + line)


def _wrap(text: str, width: int) -> list:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w) if cur else w
    if cur:
        lines.append(cur)
    return lines or [""]


# ============================================================================
# 5) TRACERS — one function per algorithm, mirroring sort_bus_lines.c.
#    Each yields Events; mutates the model in place.
# ============================================================================

def bubble_trace(model: MemoryModel) -> Iterator[Event]:
    """Mirrors bus_bubble_sort (sort_bus_lines.c:14). Sorts by name."""
    if model.n == 0:
        return
    start_idx, end_idx = 0, model.n - 1

    yield Event(
        kind="INIT",
        pointers={"start": start_idx, "end": end_idx},
        range_=(start_idx, end_idx),
        note_key="INIT_BUBBLE",
        extras={"n": model.n, "stride": STRIDE},
        show_diagram=True,
    )

    for i_counter in range(model.n - 1):
        yield Event(
            kind="PASS_START",
            pointers={"start": start_idx, "end": end_idx},
            range_=(start_idx, end_idx),
            note_key="ENTER_PASS",
            extras={"i_counter": i_counter},
        )
        inner_max = end_idx - i_counter  # j < inner_max
        for j_idx in range(0, inner_max):
            jp1 = j_idx + 1
            yield Event(
                kind="COMPARE",
                pointers={"start": start_idx, "end": end_idx, "j": j_idx, "j+1": jp1},
                range_=(start_idx, end_idx),
                note_key="COMPARE_BUBBLE",
                extras={
                    "name_j": model.cells[j_idx][0],
                    "name_jp1": model.cells[jp1][0],
                },
                show_diagram=True,
            )
            if model.cells[j_idx][0] > model.cells[jp1][0]:
                yield Event(
                    kind="SWAP",
                    pointers={"start": start_idx, "end": end_idx, "j": j_idx, "j+1": jp1},
                    range_=(start_idx, end_idx),
                    note_key="SWAP_P",
                    extras={
                        "addr_j": model.addr(j_idx),
                        "addr_jp1": model.addr(jp1),
                        "stride_dec": STRIDE,
                        "did_swap": True,
                    },
                )
                model.swap(j_idx, jp1)
                yield Event(
                    kind="AFTER_SWAP",
                    pointers={"start": start_idx, "end": end_idx, "j": j_idx, "j+1": jp1},
                    range_=(start_idx, end_idx),
                    show_diagram=True,
                )
            else:
                yield Event(kind="NO_SWAP", note_key="NO_SWAP_BUBBLE")
            if j_idx + 1 < inner_max:
                yield Event(
                    kind="ADVANCE",
                    note_key="ADVANCE_J_BUBBLE",
                    extras={
                        "from_addr": model.addr(j_idx),
                        "to_addr": model.addr(j_idx + 1),
                        "stride": STRIDE,
                    },
                )
        yield Event(
            kind="PASS_END",
            note_key="END_PASS",
            extras={"i_counter": i_counter, "landed_idx": end_idx - i_counter},
        )

    yield Event(
        kind="DONE",
        pointers={"start": start_idx, "end": end_idx},
        range_=(start_idx, end_idx),
        note_key="DONE",
        show_diagram=True,
    )


def quick_trace(model: MemoryModel) -> Iterator[Event]:
    """Mirrors bus_quick_sort + partition (sort_bus_lines.c:27,53). Sorts by distance."""
    if model.n == 0:
        return
    yield Event(
        kind="INIT",
        pointers={"start": 0, "end": model.n - 1},
        range_=(0, model.n - 1),
        note_key="INIT_QUICK",
        extras={"show_distance": True},
        show_diagram=True,
    )
    yield from _quick_recurse(model, 0, model.n - 1, depth=0)
    yield Event(
        kind="DONE",
        pointers={"start": 0, "end": model.n - 1},
        range_=(0, model.n - 1),
        note_key="DONE",
        extras={"show_distance": True},
        show_diagram=True,
    )


def _addr_or_oob(model: MemoryModel, idx: int) -> str:
    if 0 <= idx < model.n:
        return f"0x{model.addr(idx):04X}"
    return f"0x{(BASE_ADDR + idx * STRIDE):04X} (OOB)"


def _quick_recurse(model: MemoryModel, start_idx: int, end_idx: int,
                   depth: int) -> Iterator[Event]:
    yield Event(
        kind="ENTER_QUICK",
        depth=depth,
        note_key="ENTER_QUICK",
        extras={
            "start": start_idx, "end": end_idx,
            "start_addr": _addr_or_oob(model, start_idx),
            "end_addr": _addr_or_oob(model, end_idx),
        },
    )
    if start_idx >= end_idx:
        yield Event(kind="BASE_CASE", depth=depth, note_key="BASE_CASE")
        return

    pivot_idx = end_idx
    i_idx = start_idx - 1

    yield Event(
        kind="ENTER_PARTITION",
        depth=depth,
        pointers={"start": start_idx, "end": end_idx, "pivot": pivot_idx},
        range_=(start_idx, end_idx),
        note_key="ENTER_PARTITION",
        extras={"show_distance": True},
    )
    yield Event(
        kind="INIT_PIVOT_I",
        depth=depth,
        note_key="INIT_PIVOT_I",
        extras={
            "end": end_idx,
            "pivot_addr": model.addr(pivot_idx),
            "pivot_name": model.cells[pivot_idx][0],
            "pivot_val": model.cells[pivot_idx][1],
            "i_oob_addr": BASE_ADDR + (start_idx - 1) * STRIDE,
        },
    )
    yield Event(
        kind="STATE",
        depth=depth,
        pointers={"start": start_idx, "end": end_idx, "pivot": pivot_idx},
        range_=(start_idx, end_idx),
        extras={"show_distance": True},
        show_diagram=True,
    )

    j_idx = start_idx
    while j_idx < end_idx:
        yield Event(
            kind="COMPARE",
            depth=depth,
            pointers={
                "start": start_idx, "end": end_idx, "pivot": pivot_idx,
                "i": i_idx if i_idx >= 0 else None,
                "j": j_idx,
            },
            range_=(start_idx, end_idx),
            note_key="COMPARE_QUICK",
            extras={
                "j": j_idx,
                "val_j": model.cells[j_idx][1],
                "val_pivot": model.cells[pivot_idx][1],
                "show_distance": True,
            },
            show_diagram=True,
        )
        cond = model.cells[j_idx][1] <= model.cells[pivot_idx][1]
        if cond:
            if i_idx < start_idx:
                i_idx = start_idx
                yield Event(
                    kind="I_FROM_OOB", depth=depth, note_key="I_FROM_OOB",
                    extras={"i": i_idx, "i_addr": model.addr(i_idx)},
                )
            else:
                old = i_idx
                i_idx += 1
                yield Event(
                    kind="I_ADVANCE", depth=depth, note_key="I_ADVANCE",
                    extras={
                        "from_addr": model.addr(old),
                        "to_addr": model.addr(i_idx),
                        "stride": STRIDE,
                    },
                )
            if i_idx != j_idx:
                yield Event(
                    kind="SWAP_J",
                    depth=depth,
                    pointers={
                        "start": start_idx, "end": end_idx, "pivot": pivot_idx,
                        "i": i_idx, "j": j_idx,
                    },
                    range_=(start_idx, end_idx),
                    note_key="SWAP_J",
                    extras={
                        "addr_i": model.addr(i_idx),
                        "addr_j": model.addr(j_idx),
                        "did_swap": True,
                        "show_distance": True,
                    },
                )
                model.swap(i_idx, j_idx)
                yield Event(
                    kind="AFTER_SWAP",
                    depth=depth,
                    pointers={
                        "start": start_idx, "end": end_idx, "pivot": pivot_idx,
                        "i": i_idx, "j": j_idx,
                    },
                    range_=(start_idx, end_idx),
                    extras={"show_distance": True},
                    show_diagram=True,
                )
            else:
                yield Event(kind="SWAP_J_NOOP", depth=depth, note_key="SWAP_J_NOOP")
        else:
            yield Event(kind="NO_SWAP_QUICK", depth=depth, note_key="NO_SWAP_QUICK")

        if j_idx + 1 < end_idx:
            yield Event(
                kind="ADVANCE_J", depth=depth, note_key="ADVANCE_J_QUICK",
                extras={
                    "from_addr": model.addr(j_idx),
                    "to_addr": model.addr(j_idx + 1),
                    "stride": STRIDE,
                },
            )
        j_idx += 1

    if i_idx < start_idx:
        i_idx = start_idx
        yield Event(
            kind="FINAL_I_FROM_OOB", depth=depth, note_key="FINAL_I_FROM_OOB",
            extras={"i": i_idx},
        )
    else:
        i_idx += 1
        yield Event(
            kind="FINAL_I_ADVANCE", depth=depth, note_key="FINAL_I_ADVANCE",
            extras={"i": i_idx, "i_addr": model.addr(i_idx)},
        )

    if i_idx != end_idx:
        yield Event(
            kind="PIVOT_PLACE",
            depth=depth,
            pointers={
                "start": start_idx, "end": end_idx, "pivot": pivot_idx, "i": i_idx,
            },
            range_=(start_idx, end_idx),
            note_key="PIVOT_PLACE",
            extras={
                "i": i_idx, "end": end_idx,
                "i_addr": model.addr(i_idx),
                "did_swap": True,
                "show_distance": True,
            },
        )
        model.swap(i_idx, end_idx)
    else:
        yield Event(kind="PIVOT_PLACE_NOOP", depth=depth, note_key="PIVOT_PLACE_NOOP")

    pivot_landed = i_idx
    yield Event(
        kind="LEAVE_PARTITION",
        depth=depth,
        pointers={"start": start_idx, "end": end_idx, "pivot": pivot_landed},
        range_=(start_idx, end_idx),
        note_key="LEAVE_PARTITION",
        extras={
            "p": pivot_landed,
            "p_addr": model.addr(pivot_landed),
            "show_distance": True,
        },
        show_diagram=True,
    )

    yield Event(
        kind="RECURSE_LEFT", depth=depth, note_key="RECURSE_LEFT",
        extras={"start": start_idx, "end": pivot_landed - 1},
    )
    yield from _quick_recurse(model, start_idx, pivot_landed - 1, depth + 1)

    yield Event(
        kind="RECURSE_RIGHT", depth=depth, note_key="RECURSE_RIGHT",
        extras={"start": pivot_landed + 1, "end": end_idx},
    )
    yield from _quick_recurse(model, pivot_landed + 1, end_idx, depth + 1)


# ============================================================================
# 6) DRIVER — picks an algorithm, runs the pipeline, prints counters.
# ============================================================================

def run(title: str, tracer, model: MemoryModel) -> None:
    print("=" * 78)
    print(f"  {title}")
    print("=" * 78)
    comparisons, swaps = 0, 0
    for event in tracer(model):
        indent = "  " * event.depth
        if event.note_key:
            narrate(event, indent=indent)
        if event.show_diagram:
            render_diagram(model, event, indent=indent)
            print()
        if event.kind == "COMPARE":
            comparisons += 1
        if event.kind in ("SWAP", "SWAP_J", "PIVOT_PLACE") and event.extras.get("did_swap"):
            swaps += 1
    print("-" * 78)
    print(f"  Comparisons performed:  {comparisons}")
    print(f"  Swaps performed:        {swaps}")
    print()


BUBBLE_DATA = [("Dan", 0), ("Alice", 0), ("Charlie", 0)]
QUICK_DATA = [("Dan", 500), ("Alice", 200), ("Charlie", 800)]


def main(argv) -> int:
    cmd = argv[1].lower() if len(argv) > 1 else "both"
    if cmd not in ("bubble", "quick", "both"):
        print(f"usage: {argv[0]} [bubble | quick | both]", file=sys.stderr)
        return 1
    if cmd in ("bubble", "both"):
        run("BUBBLE SORT  (sort_type = by_name)",
            bubble_trace, MemoryModel(BUBBLE_DATA))
    if cmd in ("quick", "both"):
        run("QUICK SORT  (sort_type = DISTANCE)",
            quick_trace, MemoryModel(QUICK_DATA))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
