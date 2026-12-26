import json
import pprint
import sys
from pathlib import Path
from . import __version__
from .lexer import LexError, tokenize
from .parser import ParseError, parse_source
from .interpreter import Interpreter, GkRuntimeError
from .checker import check_program, format_diagnostic


def _print_error_with_span(kind: str, exc: Exception, filepath: Path, source_lines) -> None:
    line = getattr(exc, "line", 0)
    col = getattr(exc, "col", 0)
    if line and 1 <= line <= len(source_lines):
        print(f"{filepath}:{line}:{col}: {kind}: {exc}", file=sys.stderr)
        print(f"  | {source_lines[line - 1]}", file=sys.stderr)
        print(f"  | {' ' * max(col - 1, 0)}^", file=sys.stderr)
    else:
        print(f"{kind}: {exc}", file=sys.stderr)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if len(args) == 1 and args[0] in ("--version", "-V"):
        print(f"gk {__version__}")
        return 0

    if len(args) < 2 or args[0] not in ("run", "check", "ast", "tokens"):
        print("usage: gk <run [--strict]|check [--json]|ast|tokens> <file.gk>", file=sys.stderr)
        print("       gk --version", file=sys.stderr)
        return 2

    cmd = args[0]
    flags = [a for a in args[1:] if a.startswith("--")]
    paths = [a for a in args[1:] if not a.startswith("--")]

    if not paths:
        print(f"usage: gk {cmd} <file.gk>", file=sys.stderr)
        return 2

    filepath = Path(paths[0])
    if not filepath.exists():
        print(f"error: file not found: {filepath}", file=sys.stderr)
        return 1

    source = filepath.read_text(encoding="utf-8")
    source_lines = source.splitlines()

    if cmd == "tokens":
        try:
            for tok in tokenize(source):
                print(tok)
        except LexError as exc:
            _print_error_with_span("lex error", exc, filepath, source_lines)
            return 1
        return 0

    try:
        program = parse_source(source)
    except (LexError, ParseError) as exc:
        _print_error_with_span("syntax error", exc, filepath, source_lines)
        return 1

    if cmd == "ast":
        pprint.pprint(program)
        return 0

    if cmd == "check":
        diags = check_program(program)
        errors = [d for d in diags if d.severity == "error"]
        if "--json" in flags:
            payload = {
                "file": str(filepath),
                "ok": len(errors) == 0,
                "error_count": len(errors),
                "warning_count": len(diags) - len(errors),
                "diagnostics": [d.to_dict() for d in diags],
            }
            print(json.dumps(payload, indent=2))
        else:
            for d in diags:
                print(format_diagnostic(d, str(filepath), source_lines))
            if not diags:
                print(f"{filepath}: ok (no static taint or capability issues)")
            else:
                print(f"\nSummary: {len(errors)} error(s), {len(diags) - len(errors)} warning(s)")
        return 1 if errors else 0

    if "--strict" in flags:
        diags = check_program(program)
        errors = [d for d in diags if d.severity == "error"]
        if errors:
            for d in diags:
                print(format_diagnostic(d, str(filepath), source_lines), file=sys.stderr)
            return 1

    interp = Interpreter()
    try:
        out = interp.run(program)
    except GkRuntimeError as exc:
        _print_error_with_span("gk error", exc, filepath, source_lines)
        return 1

    for line in out:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
