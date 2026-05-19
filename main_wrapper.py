"""Python wrapper replacing main.c — same stdin/stdout, flow, and validation."""
import re
import sys

from bus_lines_binding import (
    BusLine,
    DISTANCE,
    DURATION,
    FREQUENCY,
    bus_bubble_sort,
    bus_quick_sort,
)

VALID_MODES = ("by_name", "by_distance", "by_duration", "by_frequency", "test")
MAX_NUM_LINES = 1_000_000   # DoS guard: each BusLine is ~36 bytes, cap allocation at ~36 MB.

# Mirrors sscanf("%20[^,],%d,%d,%d", ...): up to 20 non-comma name chars, then three ints.
_LINE_PATTERN = re.compile(r"^([^,]{1,20}),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)")


def parse_line(buffer, target):
    m = _LINE_PATTERN.match(buffer)
    if not m:
        print("Error: input must have 4 fields")
        return False
    name, dist_s, dur_s, freq_s = m.group(1), m.group(2), m.group(3), m.group(4)

    for ch in name:
        if not (("a" <= ch <= "z") or ("0" <= ch <= "9")):
            print("Error: bus name should contain only digits and small chars")
            return False

    dist, dur, freq = int(dist_s), int(dur_s), int(freq_s)

    if dist < 0 or dist > 1000:
        print("Error: distance should be an integer between 0 and 1000 (includes)")
        return False
    if dur < 10 or dur > 100:
        print("Error: duration should be an integer between 10 and 100 (includes)")
        return False
    if freq < 1 or freq > 50:
        print("Error: frequency should be an integer between 1 and 50 (includes)")
        return False

    target.name = name.encode("ascii")
    target.distance = dist
    target.duration = dur
    target.frequency = freq
    return True


def _read_num_lines():
    while True:
        print("Enter number of lines. Then enter")
        line = sys.stdin.readline()
        if not line:
            return None
        m = re.match(r"\s*(-?\d+)", line)
        if m:
            n = int(m.group(1))
            if 0 < n <= MAX_NUM_LINES:
                return n
            if n > MAX_NUM_LINES:
                print(f"Error: number of lines must not exceed {MAX_NUM_LINES}")
                continue
        print("Error: number of lines should be a positive integer")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in VALID_MODES:
        print("Usage: please provide exactly one valid argument")
        return 1

    mode = sys.argv[1]

    num_lines = _read_num_lines()
    if num_lines is None:
        return 1

    bus_array = (BusLine * num_lines)()
    valid = 0
    while valid < num_lines:
        print("Enter line info. Then enter")
        line = sys.stdin.readline()
        if not line:
            break
        if parse_line(line, bus_array[valid]):
            valid += 1

    if mode == "by_name":
        bus_bubble_sort(bus_array, num_lines)
    elif mode == "by_distance":
        bus_quick_sort(bus_array, num_lines, DISTANCE)
    elif mode == "by_duration":
        bus_quick_sort(bus_array, num_lines, DURATION)
    elif mode == "by_frequency":
        bus_quick_sort(bus_array, num_lines, FREQUENCY)
    # mode == "test" is accepted but unhandled here; the test runner lands in Step 14.

    if mode != "test":
        for i in range(num_lines):
            b = bus_array[i]
            print(f"{b.name.decode('ascii')},{b.distance},{b.duration},{b.frequency}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
