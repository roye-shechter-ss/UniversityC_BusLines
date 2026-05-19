"""Educational simulator for bus_quick_sort + partition pointer movement.

Pure Python — does NOT call sort_bus_lines.so and does NOT modify the C code.
Mirrors the Lomuto-partition logic in sort_bus_lines.c and prints a memory
diagram at each step so the reader can see pivot / start / end / i / j move
as quick_sort recursively splits the array (by distance).
"""

BASE_ADDR = 0x1000
STRIDE = 0x40
INITIAL = [("Dan", 500), ("Alice", 200), ("Charlie", 800)]

ARRAY_PREFIX = "       "
CELL_WIDTH = 11
CELL_SEP = "   "
CELL_STRIDE = CELL_WIDTH + len(CELL_SEP)


def cell_addr(idx):
    return BASE_ADDR + idx * STRIDE


def render_addresses(n):
    parts = [f"0x{cell_addr(i):04X}".center(CELL_WIDTH) for i in range(n)]
    return ARRAY_PREFIX + CELL_SEP.join(parts)


def render_borders(n):
    return ARRAY_PREFIX + CELL_SEP.join(["+---------+"] * n)


def render_names(arr):
    return ARRAY_PREFIX + CELL_SEP.join(f"| {name:^7} |" for name, _ in arr)


def render_values(arr, prefix="dist="):
    return ARRAY_PREFIX + CELL_SEP.join(
        f"|{(prefix + str(v)):^9}|" for _, v in arr
    )


def render_caret(label, idx, n):
    if idx is None or idx < 0 or idx >= n:
        return None
    width = len(ARRAY_PREFIX) + CELL_STRIDE * n
    chars = [" "] * width
    col = len(ARRAY_PREFIX) + idx * CELL_STRIDE + CELL_WIDTH // 2
    chars[col] = "^"
    return "".join(chars).rstrip() + f"   {label}"


def render_range_brackets(start_idx, end_idx, n):
    # Brackets under the cells to show the partition's active sub-range.
    if start_idx > end_idx or start_idx < 0 or end_idx >= n:
        return None
    width = len(ARRAY_PREFIX) + CELL_STRIDE * n
    chars = [" "] * width
    s = len(ARRAY_PREFIX) + start_idx * CELL_STRIDE + CELL_WIDTH // 2
    e = len(ARRAY_PREFIX) + end_idx * CELL_STRIDE + CELL_WIDTH // 2
    if s == e:
        chars[s] = "|"
    else:
        chars[s] = "["
        chars[e] = "]"
        for c in range(s + 1, e):
            chars[c] = "-"
    return "".join(chars).rstrip() + "   active range"


def print_diagram(arr, *, start_idx=None, end_idx=None,
                  pivot_idx=None, i_idx=None, j_idx=None, indent=""):
    n = len(arr)

    def line(s):
        if s is not None:
            print(indent + s)

    line(render_addresses(n))
    line(render_borders(n))
    line(render_names(arr))
    line(render_values(arr))
    line(render_borders(n))
    if start_idx is not None and end_idx is not None:
        line(render_range_brackets(start_idx, end_idx, n))
    line(render_caret("start", start_idx, n))
    line(render_caret("end",   end_idx,   n))
    line(render_caret("pivot", pivot_idx, n))
    line(render_caret("i",     i_idx,     n))
    line(render_caret("j",     j_idx,     n))


def hr(char="-", width=72, indent=""):
    print(indent + char * width)


arr = [list(t) for t in INITIAL]
log_indent_level = 0


def log(msg=""):
    print("  " * log_indent_level + msg)


def swap(a, b):
    arr[a], arr[b] = arr[b], arr[a]


def partition(start_idx, end_idx):
    indent = "  " * log_indent_level

    hr("-", indent=indent)
    log(f"PARTITION on arr[{start_idx}..{end_idx}]   "
        f"(addresses 0x{cell_addr(start_idx):04X}..0x{cell_addr(end_idx):04X})")
    hr("-", indent=indent)

    pivot_idx = end_idx
    i_idx = start_idx - 1
    log(f"pivot = end = arr[{pivot_idx}] -> \"{arr[pivot_idx][0]}\" "
        f"(distance = {arr[pivot_idx][1]})")
    log(f"i = start - 1 -> OOB sentinel at conceptual address "
        f"0x{cell_addr(start_idx) - STRIDE:04X} (one before start)")
    log()
    log("Initial state of this partition call (i is OOB, not drawn):")
    print_diagram(arr, start_idx=start_idx, end_idx=end_idx,
                  pivot_idx=pivot_idx, i_idx=None, j_idx=None, indent=indent)
    log()

    for j_idx in range(start_idx, end_idx):
        log(f"--- j = arr[{j_idx}] -> \"{arr[j_idx][0]}\" "
            f"(distance = {arr[j_idx][1]}) ---")
        cond = arr[j_idx][1] <= arr[pivot_idx][1]
        log(f"  test:  arr[j].distance ({arr[j_idx][1]}) "
            f"<= pivot.distance ({arr[pivot_idx][1]})  ->  "
            f"{'TRUE' if cond else 'FALSE'}")

        if cond:
            if i_idx < start_idx:
                i_idx = start_idx
                log(f"  i was OOB, so i = start = arr[{i_idx}]")
            else:
                i_idx += 1
                log(f"  i++  ->  i = arr[{i_idx}]")
            if i_idx != j_idx:
                log(f"  swap *i and *j  ->  exchange arr[{i_idx}] with arr[{j_idx}]")
                swap(i_idx, j_idx)
            else:
                log("  i == j, so the swap is a no-op (same address)")
        else:
            log("  cond is FALSE, no swap, i does not advance")

        log()
        log("  State after this j iteration:")
        print_diagram(arr, start_idx=start_idx, end_idx=end_idx,
                      pivot_idx=pivot_idx, i_idx=i_idx, j_idx=j_idx,
                      indent=indent)
        log()

    log(f"j-loop done (j reached end = 0x{cell_addr(end_idx):04X}).")
    if i_idx < start_idx:
        i_idx = start_idx
        log(f"i was OOB, so i = start = arr[{i_idx}]")
    else:
        i_idx += 1
        log(f"i++  ->  i = arr[{i_idx}]  (slot where the pivot belongs)")

    if i_idx != end_idx:
        log(f"Final swap: exchange arr[{i_idx}] with pivot arr[{end_idx}] "
            "-> pivot drops into its sorted position.")
        swap(i_idx, end_idx)
    else:
        log("i == end, final swap is a no-op (pivot already in place).")

    pivot_landed = i_idx
    log()
    log(f"State after partition: pivot now at arr[{pivot_landed}].")
    log("Everything to the left of the pivot is <= pivot; everything to the right is >.")
    print_diagram(arr, start_idx=start_idx, end_idx=end_idx,
                  pivot_idx=pivot_landed, i_idx=None, j_idx=None, indent=indent)
    log()
    log(f"partition() returns pivot pointer p = arr[{pivot_landed}] "
        f"(0x{cell_addr(pivot_landed):04X})")
    return pivot_landed


def quick_sort(start_idx, end_idx, label=""):
    global log_indent_level
    indent = "  " * log_indent_level
    hr("=", indent=indent)
    log(f"QUICK SORT call {label}: range arr[{start_idx}..{end_idx}]")
    hr("=", indent=indent)

    if start_idx >= end_idx:
        log("start >= end -> base case, return immediately.")
        log()
        return

    log("start < end -> partition, then recurse on each side.")
    log()
    p = partition(start_idx, end_idx)
    log()

    log(f">> recurse LEFT on arr[{start_idx}..{p - 1}]")
    log_indent_level += 1
    quick_sort(start_idx, p - 1, label="(left)")
    log_indent_level -= 1

    log(f">> recurse RIGHT on arr[{p + 1}..{end_idx}]")
    log_indent_level += 1
    quick_sort(p + 1, end_idx, label="(right)")
    log_indent_level -= 1


def main():
    hr("=")
    print("QUICK SORT VISUALIZATION  (sort_type = DISTANCE)")
    hr("=")
    print()
    print("Records as (name, distance). Sorting ascending by distance.")
    print("Initial array:")
    print()
    print_diagram(arr, start_idx=0, end_idx=len(arr) - 1)
    print()
    quick_sort(0, len(arr) - 1, label="(root)")
    hr("=")
    print("FINAL SORTED ARRAY")
    hr("=")
    print()
    print_diagram(arr, start_idx=0, end_idx=len(arr) - 1)
    print()
    print("Contrast with bubble_sort:")
    print("  - i is a POINTER here, not a counter; it starts at start - 1 (OOB).")
    print("  - j is compared to the PIVOT (fixed at end), not to j+1.")
    print("  - i advances conditionally (only when arr[j] <= pivot); j every iter.")
    print("  - Recursion (not nested loops) drives the work — each call shrinks the range.")
    print("  - start and end change PER recursive call; in bubble_sort they were fixed.")


if __name__ == "__main__":
    main()
