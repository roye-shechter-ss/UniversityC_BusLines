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

try:
    _lib = ctypes.CDLL(_LIB_PATH)
except OSError as _load_err:
    raise OSError(
        f"Failed to load shared library: {_LIB_PATH}\n"
        f"Underlying error: {_load_err}\n\n"
        "Did you build it? From a Linux/WSL shell, run:\n"
        "    gcc -shared -fPIC sort_bus_lines.c -o sort_bus_lines.so\n"
        "(The .so is a Linux ELF — it will not load on bare Windows without WSL.)"
    ) from _load_err

_lib.bus_bubble_sort.argtypes = [ctypes.POINTER(BusLine), ctypes.POINTER(BusLine)]
_lib.bus_bubble_sort.restype = None

_lib.bus_quick_sort.argtypes = [
    ctypes.POINTER(BusLine),
    ctypes.POINTER(BusLine),
    ctypes.c_int,
]
_lib.bus_quick_sort.restype = None


def _validate_buffer(bus_array, n):
    # Reject inputs that would cause out-of-bounds reads/writes inside the C library.
    # n is a Python int that gets used directly as a length count for the C sort.
    if not isinstance(n, int):
        raise TypeError(f"n must be int, got {type(n).__name__}")
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    try:
        buf_len = len(bus_array)
    except TypeError as exc:
        raise TypeError(
            "bus_array must be a ctypes array of BusLine, not a single struct"
        ) from exc
    if n > buf_len:
        raise ValueError(
            f"n={n} exceeds bus_array buffer length {buf_len} — would read OOB in C"
        )


def _start_end(bus_array, n):
    # C functions treat `end` as inclusive — it points to the LAST element, not one past it.
    start = ctypes.cast(bus_array, ctypes.POINTER(BusLine))
    end = ctypes.cast(
        ctypes.addressof(bus_array) + (n - 1) * ctypes.sizeof(BusLine),
        ctypes.POINTER(BusLine),
    )
    return start, end


def bus_bubble_sort(bus_array, n):
    """Sort `bus_array[0..n-1]` in place by .name (lexicographic). Mirrors the C function name."""
    _validate_buffer(bus_array, n)
    if n <= 1:
        return
    start, end = _start_end(bus_array, n)
    _lib.bus_bubble_sort(start, end)


def bus_quick_sort(bus_array, n, sort_type):
    """Sort `bus_array[0..n-1]` in place by the numeric field selected via SortType."""
    _validate_buffer(bus_array, n)
    if n <= 1:
        return
    start, end = _start_end(bus_array, n)
    _lib.bus_quick_sort(start, end, sort_type)
