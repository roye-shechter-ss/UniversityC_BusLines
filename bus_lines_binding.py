"""ctypes binding for sort_bus_lines.so."""
import ctypes
import os

NAME_LEN = 21


class BusLine(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char * NAME_LEN),
        ("distance", ctypes.c_int),
        ("duration", ctypes.c_int),
        ("frequency", ctypes.c_int),
    ]


DISTANCE = 0
DURATION = 1
FREQUENCY = 2

_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sort_bus_lines.so")
_lib = ctypes.CDLL(_LIB_PATH)

_lib.bus_bubble_sort.argtypes = [ctypes.POINTER(BusLine), ctypes.POINTER(BusLine)]
_lib.bus_bubble_sort.restype = None

_lib.bus_quick_sort.argtypes = [
    ctypes.POINTER(BusLine),
    ctypes.POINTER(BusLine),
    ctypes.c_int,
]
_lib.bus_quick_sort.restype = None


def _start_end(bus_array, n):
    # C functions treat `end` as inclusive — it points to the LAST element, not one past it.
    start = ctypes.cast(bus_array, ctypes.POINTER(BusLine))
    end = ctypes.cast(
        ctypes.addressof(bus_array) + (n - 1) * ctypes.sizeof(BusLine),
        ctypes.POINTER(BusLine),
    )
    return start, end


def bubble_sort_by_name(bus_array, n):
    if n <= 1:
        return
    start, end = _start_end(bus_array, n)
    _lib.bus_bubble_sort(start, end)


def quick_sort(bus_array, n, sort_type):
    if n <= 1:
        return
    start, end = _start_end(bus_array, n)
    _lib.bus_quick_sort(start, end, sort_type)
