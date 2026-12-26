# Real C ABI shared library example

Build the shared library locally with `gcc` or `clang`:

```bash
cd examples/c_lib
make
```

This produces `libgk_demo.so` (Linux) or `libgk_demo.dylib` (macOS) exposing `gk_add` and `gk_str_len` over the standard C ABI. In `gk`, all foreign call outputs are marked `tainted=True` by default until explicitly sanitized.
