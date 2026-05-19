"""Educational simulator for bus_bubble_sort pointer movement.

Pure-Python visualization — does NOT call the C library and does NOT modify
sort_bus_lines.c. Prints a memory diagram at each step so the reader can see
where start, end, j, and j+1 point as the sort runs over
["Dan", "Alice", "Charlie"].
"""

BASE_ADDR = 0x1000
STRIDE = 0x40                       # illustrative sizeof(BusLine)
INITIAL = ["Dan", "Alice", "Charlie"]

ARRAY_PREFIX = "       "
CELL_WIDTH = 11                     # width of "+---------+"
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
    parts = [f"| {name:^7} |" for name in arr]
    return ARRAY_PREFIX + CELL_SEP.join(parts)


def render_caret(label, idx, n):
    width = len(ARRAY_PREFIX) + CELL_STRIDE * n
    chars = [" "] * width
    col = len(ARRAY_PREFIX) + idx * CELL_STRIDE + CELL_WIDTH // 2
    chars[col] = "^"
    return "".join(chars).rstrip() + f"   {label}"


def print_diagram(arr, pointers):
    n = len(arr)
    print(render_addresses(n))
    print(render_borders(n))
    print(render_names(arr))
    print(render_borders(n))
    for label, idx in pointers:
        print(render_caret(label, idx, n))


def hr(char="-", width=64):
    print(char * width)


def simulate():
    arr = list(INITIAL)
    n = len(arr)
    start_idx, end_idx = 0, n - 1
    comparisons, swaps = 0, 0

    hr("=")
    print("INITIAL STATE")
    hr("=")
    print()
    print_diagram(arr, [("start", start_idx), ("end", end_idx)])
    print()
    print("Pointer arithmetic recap:")
    print(f"  start = 0x{cell_addr(start_idx):04X}")
    print(f"  end   = 0x{cell_addr(end_idx):04X}")
    print(f"  n     = end - start + 1 = {end_idx - start_idx + 1}  (element count, "
          f"since pointer subtraction divides by sizeof(BusLine))")
    print(f"  j++   advances by sizeof(BusLine) = 0x{STRIDE:X} bytes — one whole struct.")
    print()

    for i in range(n - 1):
        inner_bound_addr = cell_addr(end_idx) - i * STRIDE
        last_j_idx = end_idx - i - 1
        hr()
        print(f"Outer pass: i = {i}   (counter — NOT a pointer)")
        print(f"Inner bound:  j < end - i  =  0x{inner_bound_addr:04X}   "
              f"(stops at arr[{last_j_idx + 1}])")
        hr()
        print()

        j_idx = start_idx
        while j_idx <= last_j_idx:
            comparisons += 1
            jp1_idx = j_idx + 1
            left, right = arr[j_idx], arr[jp1_idx]

            print(f"Comparison #{comparisons}:  "
                  f"j = 0x{cell_addr(j_idx):04X} (\"{left}\")   vs   "
                  f"j+1 = 0x{cell_addr(jp1_idx):04X} (\"{right}\")")
            print()
            print_diagram(arr, [
                ("start", start_idx),
                ("j",     j_idx),
                ("j+1",   jp1_idx),
                ("end",   end_idx),
            ])
            print()

            if left > right:                # mirrors strcmp(left, right) > 0
                swaps += 1
                print(f"  strcmp(\"{left}\", \"{right}\") > 0   →   SWAP "
                      f"(exchange the bytes at 0x{cell_addr(j_idx):04X} and "
                      f"0x{cell_addr(jp1_idx):04X})")
                arr[j_idx], arr[jp1_idx] = arr[jp1_idx], arr[j_idx]
                print()
                print("  Array after swap (note: j and j+1 still point to the "
                      "same addresses — only the contents changed):")
                print()
                print_diagram(arr, [
                    ("start", start_idx),
                    ("j",     j_idx),
                    ("j+1",   jp1_idx),
                    ("end",   end_idx),
                ])
            else:
                print(f"  strcmp(\"{left}\", \"{right}\") <= 0   →   no swap")
            print()

            j_idx += 1

        print(f"End of pass i = {i}: the largest unsorted element has bubbled "
              f"to arr[{end_idx - i}].")
        print()

    hr("=")
    print("FINAL SORTED STATE")
    hr("=")
    print()
    print_diagram(arr, [("start", start_idx), ("end", end_idx)])
    print()
    print(f"Comparisons performed: {comparisons}")
    print(f"Swaps performed:       {swaps}")
    print()
    print("Key takeaway: start and end never moved. j walked from start to end-i, "
          "advancing\nby sizeof(BusLine) on each j++. All reordering came from "
          "swapping the BYTES at\nfixed addresses, not from reassigning the pointers.")


if __name__ == "__main__":
    simulate()
