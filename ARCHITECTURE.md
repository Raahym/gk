# gk Architecture (v0.1 -> v1.0)

## Design Goal

One minimal language frontend that compiles to a single security-typed intermediate representation (IR), bridging existing ecosystems through the **C ABI** instead of reimplementing every runtime from scratch.

```text
  .gk source
      |
      v
  [ Lexer ]         gk/lexer.py
      |
      v
  [ Parser ]        gk/parser.py
      |
      v
  [ AST ]           gk/ast_nodes.py
      |
      +---> v0.1: Tree-walk interpreter with runtime taint & capabilities
      |
      v
  [ Shared IR ]     (v0.2) SSA-style IR with Taint + Capability metadata
      |
      +---> C / C++    (gcc/clang via generated C header + ABI struct)
      +---> Rust       (cdylib exporting extern "C" symbols)
      +---> Python     (ctypes / cffi bridge; prototype in gk/ffi_bridge.py)
      +---> R          (.Call / Rcpp bridge over the same C ABI)
```

## Security Model

### 1. Taint Tracking
Every runtime value is wrapped in `GkValue(value, tainted=False, origin=None)`.
- `tainted("...")` or values returned from FFI/foreign functions start with `tainted=True`.
- Binary operations propagate taint: if either operand is tainted, the result is tainted.
- Privileged sinks (`exec`, `read_file`, `http_get`) raise `SecurityError` when passed a tainted value.
- `sanitize(value)` explicitly clears taint for a validated value. (In v0.2, `sanitize` will take typed validators like `sanitize_path`, `sanitize_shell`, `sanitize_sql`.)

### 2. Capability Gates
Programs must explicitly declare privileged capabilities before using them:
- `cap fs` allows `read_file(path)`
- `cap net` allows `http_get(url)`
- `cap exec` allows `exec(cmd)`

Calling a privileged sink without declaring its capability raises `SecurityError` before execution.

### 3. Foreign Function Interface (FFI)
All cross-language calls pass through `ffi_bridge.py` in v0.1:
- **Zero implicit trust**: every return value from Python or C ABI functions is marked `tainted=True`.
- **Same contract for all languages**: C, C++, Rust (`#[no_mangle] extern "C"`), Python (`ctypes`), and R (`.Call`) all converge on the C ABI boundary.

## Milestones

- **v0.1 (done)**: Lexer, parser, AST, interpreter, runtime taint propagation, capability gates, CLI, tests, and minimal C/Python bridge proof of concept.
- **v0.2**: Loops (`while`, `for`), arrays/maps, static taint checker pass before execution, typed sanitizers.
- **v0.3**: Shared bytecode/IR emitter + C codegen backend (`gk build --target c`).
- **v0.4**: Rust `cdylib` and R `.Call` interop examples sharing the same C ABI header (`gk_abi.h`).
