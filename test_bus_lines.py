"""Test suite for the bus_lines C sort bindings and the Python parse_line."""
import pytest

from bus_lines_binding import (
    BusLine,
    DISTANCE,
    DURATION,
    FREQUENCY,
    bus_bubble_sort,
    bus_quick_sort,
)
from main_wrapper import parse_line


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

def make_array(records):
    """records: list of (name, distance, duration, frequency) tuples."""
    n = len(records)
    arr = (BusLine * n)()
    for i, (name, dist, dur, freq) in enumerate(records):
        arr[i].name = name.encode("ascii")
        arr[i].distance = dist
        arr[i].duration = dur
        arr[i].frequency = freq
    return arr


def names(arr, n):
    return [arr[i].name for i in range(n)]


def distances(arr, n):
    return [arr[i].distance for i in range(n)]


def durations(arr, n):
    return [arr[i].duration for i in range(n)]


def frequencies(arr, n):
    return [arr[i].frequency for i in range(n)]


# ===========================================================================
# Bubble sort — sorts by .name lexicographically
# ===========================================================================

def test_bubble_sort_basic():
    arr = (BusLine * 2)()
    arr[0].name = b"lineb"
    arr[1].name = b"linea"
    bus_bubble_sort(arr, 2)
    assert arr[0].name == b"linea"
    assert arr[1].name == b"lineb"


def test_bubble_sort_n_equals_one():
    arr = (BusLine * 1)()
    arr[0].name = b"only"
    bus_bubble_sort(arr, 1)
    assert arr[0].name == b"only"


def test_bubble_sort_already_sorted():
    arr = make_array([("aaa", 0, 10, 1), ("bbb", 0, 10, 1), ("ccc", 0, 10, 1)])
    bus_bubble_sort(arr, 3)
    assert names(arr, 3) == [b"aaa", b"bbb", b"ccc"]


def test_bubble_sort_reverse_sorted():
    arr = make_array([("ccc", 0, 10, 1), ("bbb", 0, 10, 1), ("aaa", 0, 10, 1)])
    bus_bubble_sort(arr, 3)
    assert names(arr, 3) == [b"aaa", b"bbb", b"ccc"]


def test_bubble_sort_all_duplicate_names():
    arr = make_array([("same", 0, 10, 1)] * 4)
    bus_bubble_sort(arr, 4)
    assert names(arr, 4) == [b"same"] * 4


def test_bubble_sort_does_not_touch_other_fields():
    arr = make_array([("b", 500, 30, 10), ("a", 200, 60, 20)])
    bus_bubble_sort(arr, 2)
    assert names(arr, 2) == [b"a", b"b"]
    # The row that originally had name="a" carried (200, 60, 20); after sort it
    # should be in slot 0 with its companion fields intact (rows move together).
    assert arr[0].distance == 200 and arr[0].duration == 60 and arr[0].frequency == 20
    assert arr[1].distance == 500 and arr[1].duration == 30 and arr[1].frequency == 10


# ===========================================================================
# Quick sort — sorts by the numeric field selected via SortType
# ===========================================================================

def test_quick_sort_by_distance_basic():
    arr = make_array([("a", 500, 10, 1), ("b", 100, 10, 1), ("c", 300, 10, 1)])
    bus_quick_sort(arr, 3, DISTANCE)
    assert distances(arr, 3) == [100, 300, 500]


def test_quick_sort_by_distance_n_equals_one():
    arr = make_array([("only", 42, 10, 1)])
    bus_quick_sort(arr, 1, DISTANCE)
    assert arr[0].distance == 42
    assert arr[0].name == b"only"


def test_quick_sort_by_distance_already_sorted():
    arr = make_array([("a", 100, 10, 1), ("b", 200, 10, 1), ("c", 300, 10, 1)])
    bus_quick_sort(arr, 3, DISTANCE)
    assert distances(arr, 3) == [100, 200, 300]


def test_quick_sort_by_distance_reverse_sorted():
    # Lomuto pivot = end → worst case here, but result must still be sorted.
    arr = make_array([("a", 300, 10, 1), ("b", 200, 10, 1), ("c", 100, 10, 1)])
    bus_quick_sort(arr, 3, DISTANCE)
    assert distances(arr, 3) == [100, 200, 300]


def test_quick_sort_by_distance_all_duplicates():
    arr = make_array([("a", 50, 10, 1)] * 5)
    bus_quick_sort(arr, 5, DISTANCE)
    assert distances(arr, 5) == [50] * 5


def test_quick_sort_by_duration():
    arr = make_array([("a", 0, 80, 1), ("b", 0, 20, 1), ("c", 0, 50, 1)])
    bus_quick_sort(arr, 3, DURATION)
    assert durations(arr, 3) == [20, 50, 80]


def test_quick_sort_by_frequency():
    arr = make_array([("a", 0, 10, 30), ("b", 0, 10, 10), ("c", 0, 10, 20)])
    bus_quick_sort(arr, 3, FREQUENCY)
    assert frequencies(arr, 3) == [10, 20, 30]


def test_quick_sort_large_random_is_sorted():
    # Spot-check a moderate-size unsorted input ends up monotonic.
    raw = [("n%d" % i, (i * 37) % 991, 10, 1) for i in range(50)]
    arr = make_array(raw)
    bus_quick_sort(arr, 50, DISTANCE)
    d = distances(arr, 50)
    assert d == sorted(d)


# ===========================================================================
# parse_line — happy path and a full set of negative cases
# ===========================================================================

def test_parse_line_happy_path():
    out = BusLine()
    assert parse_line("linea,500,30,10", out) is True
    assert out.name == b"linea"
    assert out.distance == 500
    assert out.duration == 30
    assert out.frequency == 10


def test_parse_line_name_exactly_20_chars():
    out = BusLine()
    long_name = "a" * 20
    assert parse_line(f"{long_name},500,30,10", out) is True
    assert out.name == long_name.encode("ascii")


def test_parse_line_name_too_long():
    # 21 non-comma chars before the next comma → sscanf-equivalent failure.
    out = BusLine()
    assert parse_line("a" * 21 + ",500,30,10", out) is False


def test_parse_line_invalid_distance_negative():
    assert parse_line("linea,-5,20,5", BusLine()) is False


def test_parse_line_invalid_distance_too_high():
    assert parse_line("linea,1001,20,5", BusLine()) is False


def test_parse_line_invalid_duration_too_low():
    assert parse_line("linea,500,9,5", BusLine()) is False


def test_parse_line_invalid_duration_too_high():
    assert parse_line("linea,500,101,5", BusLine()) is False


def test_parse_line_invalid_frequency_zero():
    assert parse_line("linea,500,30,0", BusLine()) is False


def test_parse_line_invalid_frequency_too_high():
    assert parse_line("linea,500,30,51", BusLine()) is False


def test_parse_line_invalid_name_uppercase():
    assert parse_line("Line_A,500,30,10", BusLine()) is False


def test_parse_line_invalid_name_special_char():
    assert parse_line("line!a,500,30,10", BusLine()) is False


def test_parse_line_missing_fields():
    assert parse_line("linea,500,30", BusLine()) is False


def test_parse_line_empty_distance_field():
    assert parse_line("linea,,30,10", BusLine()) is False


def test_parse_line_extra_trailing_content_is_ok():
    # sscanf("%20[^,],%d,%d,%d", ...) stops after the 4th conversion; trailing
    # bytes are ignored. Our regex matches that behaviour.
    out = BusLine()
    assert parse_line("linea,500,30,10,ignored,trailing", out) is True
    assert out.frequency == 10


# ===========================================================================
# ctypes boundary safety — verifies the new _validate_buffer guard
# ===========================================================================

def test_boundary_n_exceeds_buffer_bubble_raises():
    arr = (BusLine * 3)()
    with pytest.raises(ValueError, match="exceeds bus_array buffer length"):
        bus_bubble_sort(arr, 10)


def test_boundary_n_exceeds_buffer_quick_raises():
    arr = (BusLine * 3)()
    with pytest.raises(ValueError, match="exceeds bus_array buffer length"):
        bus_quick_sort(arr, 10, DISTANCE)


def test_boundary_n_negative_raises():
    arr = (BusLine * 3)()
    with pytest.raises(ValueError, match="non-negative"):
        bus_bubble_sort(arr, -1)


def test_boundary_n_equal_to_buffer_ok():
    arr = make_array([("b", 0, 10, 1), ("a", 0, 10, 1)])
    bus_bubble_sort(arr, 2)
    assert names(arr, 2) == [b"a", b"b"]


def test_boundary_passing_single_struct_not_array_raises():
    single = BusLine()
    with pytest.raises(TypeError, match="ctypes array"):
        bus_bubble_sort(single, 1)
