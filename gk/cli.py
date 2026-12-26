import pprint
import sys
from pathlib import Path
from .lexer import tokenize
from .parser import parse_source
from .interpreter import Interpreter, GkRuntimeError


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 2 or args[0] not in ("run", "ast", "tokens"):
        print("usage: gk <run|ast|tokens> <file.gk>", file=sys.stderr)
        return 2

    cmd, filepath = args[0], Path(args[1])
    if not filepath.exists():
        print(f"error: file not found: {filepath}", file=sys.stderr)
        return 1

    source = filepath.read_text(encoding="utf-8")

    if cmd == "tokens":
        for tok in tokenize(source):
            print(tok)
        return 0

    program = parse_source(source)

    if cmd == "ast":
        pprint.pprint(program)
        return 0

    interp = Interpreter()
    try:
        out = interp.run(program)
    except GkRuntimeError as exc:
        print(f"gk error: {exc}", file=sys.stderr)
        return 1

    for line in out:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
