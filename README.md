# gk

Minimalist, security-first scripting language built around **default taint tracking**, **explicit capability gates**, and a **universal C ABI interop roadmap**.

```text
gk run examples/hello.gk
```

> **Status:** v0.1 prototype (pure-Python reference interpreter, zero external dependencies). Intended for experimenting with language-level security guardrails and shaping the core spec before building the compiled IR and native runtime.

## Why gk

Most scripting languages treat security as an afterthought bolted on with linters or containers. `gk` builds two core guarantees straight into the language:

1. **Taint tracking by default**: values from untrusted inputs and foreign FFI calls carry a `tainted` flag at runtime. Sensitive sinks (`exec()`, `read_file()`, `http_get()`) block tainted data until it passes through `sanitize()`.
2. **Explicit capability gates**: privileged effects require top-level `cap` declarations (`cap fs`, `cap net`, `cap exec`). A script cannot silently touch disk, network, or shell.
3. **Clean general-purpose core**: variables, functions, conditionals, expressions, strings, numbers, and booleans with minimal syntax.
4. **C ABI interop roadmap**: designed around one shared IR targeting C, C++, Rust, Python, and R over the C ABI. See [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Live Terminal Demos

### 1. Hello World & C ABI FFI (foreign outputs tainted by default)

![gk hello and C ABI FFI demo](docs/images/01-hello-and-c-ffi.png)

### 2. Runtime Taint Tracking (sanitized allowed vs raw sink blocked)

![gk taint tracking demo](docs/images/02-taint-tracking.png)

### 3. Capability-Gated Effects (`cap fs` required for file reads)

![gk capability gates demo](docs/images/03-capability-gates.png)

### 4. Unit Tests & AST Inspector

![gk tests and AST inspector](docs/images/04-tests-and-ast.png)

## Quick start

Run directly with Python 3.10+:

```bash
git clone https://github.com/kukrejaagirish/gk.git
cd gk
python3 -m gk.cli run examples/hello.gk
python3 -m gk.cli run examples/taint_demo.gk
python3 -m gk.cli run examples/cap_demo.gk
python3 -m gk.cli ast examples/hello.gk
python3 -m gk.cli tokens examples/hello.gk
```

Or install the `gk` command locally:

```bash
pip install -e .
gk run examples/hello.gk
```

Run tests:

```bash
python3 -m unittest discover -s tests -v
```

## Example

```gk
cap exec

let raw = tainted("ls -la")
let clean = sanitize(raw)
print exec(clean)
```

Remove `sanitize(raw)` or `cap exec` and the runtime fails closed before reaching the sink.

## Layout

```text
gk/
  lexer.py        Tokenizer with line/column positions
  ast_nodes.py    Typed AST dataclasses
  parser.py       Recursive-descent parser
  interpreter.py  Tree-walk interpreter with taint & capability enforcement
  ffi_bridge.py   Minimal Python/C ABI bridge (foreign outputs tainted by default)
  cli.py          CLI runner (`run`, `ast`, `tokens`)
examples/
  hello.gk
  taint_demo.gk
  cap_demo.gk
docs/images/
  01-hello-and-c-ffi.png
  02-taint-tracking.png
  03-capability-gates.png
  04-tests-and-ast.png
tests/
  test_gk.py
ARCHITECTURE.md
pyproject.toml
```

## Roadmap

- **v0.2:** loops, arrays/maps, richer error spans, and a static taint/capability checker before execution
- **v0.3:** shared IR and bytecode VM for faster execution and easier tooling
- **v0.4:** real C and Rust `cdylib` FFI examples over the C ABI, plus Python `ctypes` and R `.Call` bridges

## License

MIT — see [`LICENSE`](LICENSE).
