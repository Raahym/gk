# C++ C ABI example

This library exports `gk_add` and `gk_str_len` with C linkage, so callers
can load them without C++ name mangling. The length is in bytes, excluding
the terminating NUL; a null pointer returns zero.

From this directory, build on Linux with:

```bash
g++ -shared -fPIC -O2 -Wall -Wextra -o libgk_demo.so gk_demo.cpp
```

On macOS, use:

```bash
c++ -dynamiclib -fPIC -O2 -Wall -Wextra -o libgk_demo.dylib gk_demo.cpp
```

On Windows with MinGW:

```powershell
g++ -shared -O2 -Wall -Wextra -o gk_demo.dll gk_demo.cpp
```

Load the library from this directory with Python:

```python
import ctypes
import sys
from pathlib import Path

name = "gk_demo.dll" if sys.platform == "win32" else (
    "libgk_demo.dylib" if sys.platform == "darwin" else "libgk_demo.so"
)
lib = ctypes.CDLL(str(Path.cwd() / name))
lib.gk_add.argtypes = [ctypes.c_int, ctypes.c_int]
lib.gk_add.restype = ctypes.c_int
lib.gk_str_len.argtypes = [ctypes.c_char_p]
lib.gk_str_len.restype = ctypes.c_size_t
print(lib.gk_add(2, 3))
print(lib.gk_str_len("hello".encode("utf-8")))
```

Every foreign return value is tainted by default in gk. This standalone
`ctypes` example does not apply gk's tracking automatically. Validate values
before calling `sanitize()` and passing them to a privileged sink.
