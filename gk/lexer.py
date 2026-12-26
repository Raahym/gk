from dataclasses import dataclass
from typing import List


class LexError(SyntaxError):
    def __init__(self, message: str, line: int = 0, col: int = 0):
        super().__init__(message)
        self.line = line
        self.col = col


KEYWORDS = {
    "let": "LET",
    "fn": "FN",
    "return": "RETURN",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "for": "FOR",
    "in": "IN",
    "break": "BREAK",
    "continue": "CONTINUE",
    "print": "PRINT",
    "cap": "CAP",
    "true": "TRUE",
    "false": "FALSE",
    "tainted": "TAINTED",
    "sanitize": "SANITIZE",
    "ffi_call": "FFI_CALL",
}

SINGLE_CHAR_TOKENS = {
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    "[": "LBRACKET",
    "]": "RBRACKET",
    ":": "COLON",
    ",": "COMMA",
    ";": "SEMICOLON",
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "%": "PERCENT",
    "=": "EQUAL",
    "<": "LT",
    ">": "GT",
    "!": "BANG",
}

TWO_CHAR_TOKENS = {
    "==": "EQEQ",
    "!=": "BANGEQ",
    "<=": "LTEQ",
    ">=": "GTEQ",
    "&&": "ANDAND",
    "||": "OROR",
}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int

    def __repr__(self) -> str:
        return f"Token({self.kind}, {self.value!r}, {self.line}:{self.col})"


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    line = 1
    col = 1
    n = len(source)

    while i < n:
        ch = source[i]

        if ch in " \t\r":
            i += 1
            col += 1
            continue

        if ch == "\n":
            i += 1
            line += 1
            col = 1
            continue

        if ch == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue

        if i + 1 < n and source[i : i + 2] in TWO_CHAR_TOKENS:
            op = source[i : i + 2]
            tokens.append(Token(TWO_CHAR_TOKENS[op], op, line, col))
            i += 2
            col += 2
            continue

        if ch in SINGLE_CHAR_TOKENS:
            tokens.append(Token(SINGLE_CHAR_TOKENS[ch], ch, line, col))
            i += 1
            col += 1
            continue

        if ch == '"':
            start_line, start_col = line, col
            i += 1
            col += 1
            buf = []
            while i < n and source[i] != '"':
                if source[i] == "\\" and i + 1 < n:
                    nxt = source[i + 1]
                    buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                    i += 2
                    col += 2
                else:
                    if source[i] == "\n":
                        line += 1
                        col = 1
                    else:
                        col += 1
                    buf.append(source[i])
                    i += 1
            if i >= n:
                raise LexError(f"Unterminated string at {start_line}:{start_col}", start_line, start_col)
            i += 1
            col += 1
            tokens.append(Token("STRING", "".join(buf), start_line, start_col))
            continue

        if ch.isdigit():
            start_col = col
            start = i
            has_dot = False
            while i < n and (source[i].isdigit() or (source[i] == "." and not has_dot)):
                if source[i] == ".":
                    has_dot = True
                i += 1
                col += 1
            tokens.append(Token("NUMBER", source[start:i], line, start_col))
            continue

        if ch.isalpha() or ch == "_":
            start_col = col
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
                col += 1
            word = source[start:i]
            kind = KEYWORDS.get(word, "IDENT")
            tokens.append(Token(kind, word, line, start_col))
            continue

        raise LexError(f"Unexpected character {ch!r} at {line}:{col}", line, col)

    tokens.append(Token("EOF", "", line, col))
    return tokens
