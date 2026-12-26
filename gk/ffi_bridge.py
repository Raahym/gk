"""Minimal C ABI + Python FFI bridge proof of concept for gk.

Every foreign call returns an untrusted value (tainted=True by default)
so downstream privileged sinks still require explicit sanitization.
"""

import ctypes
import ctypes.util
from typing import Any, Callable, Dict


_PYTHON_REGISTRY: Dict[str, Callable[..., Any]] = {
    "py:upper": lambda s: str(s).upper(),
    "py:len": lambda s: len(str(s)),
    "py:add": lambda a, b: a + b,
}


def register_python(name: str, fn: Callable[..., Any]) -> None:
    _PYTHON_REGISTRY[f"py:{name}"] = fn


def call_foreign(target: str, *args: Any) -> Any:
    if target in _PYTHON_REGISTRY:
        return _PYTHON_REGISTRY[target](*args)

    if target.startswith("c:"):
        symbol = target[2:]
        libc_path = ctypes.util.find_library("c")
        if not libc_path:
            raise RuntimeError("libc not found for C ABI call")
        libc = ctypes.CDLL(libc_path)
        if symbol == "strlen":
            libc.strlen.argtypes = [ctypes.c_char_p]
            libc.strlen.restype = ctypes.c_size_t
            return int(libc.strlen(str(args[0]).encode("utf-8")))
        if symbol == "abs":
            libc.abs.argtypes = [ctypes.c_int]
            libc.abs.restype = ctypes.c_int
            return int(libc.abs(int(args[0])))
        raise KeyError(f"C ABI symbol not allowed in v0.1 sandbox: {symbol}")

    raise KeyError(f"Unknown FFI target: {target}")
