import pytest
from bus_lines_binding import BusLine, DISTANCE, bubble_sort_by_name, quick_sort
from main_wrapper import parse_line

def test_sort_by_name():
    arr = (BusLine * 2)()
    arr[0].name = b"line_b"; arr[1].name = b"line_a"
    bubble_sort_by_name(arr, 2)
    assert arr[0].name == b"line_a"
    assert arr[1].name == b"line_b"

def test_parse_line_invalid_distance():
    dummy = BusLine()
    assert parse_line("line_a,-5,20,5", dummy) is False
