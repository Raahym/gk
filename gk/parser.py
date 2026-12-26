from typing import List, Optional
from .lexer import Token, tokenize
from . import ast_nodes as ast


class ParseError(SyntaxError):
    pass


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def match(self, *kinds: str) -> Optional[Token]:
        if self.peek().kind in kinds:
            return self.advance()
        return None

    def expect(self, kind: str, msg: str = "") -> Token:
        tok = self.peek()
        if tok.kind != kind:
            detail = msg or f"Expected {kind}, got {tok.kind} ({tok.value!r})"
            raise ParseError(f"{detail} at {tok.line}:{tok.col}")
        return self.advance()

    def parse(self) -> ast.Program:
        stmts = []
        while self.peek().kind != "EOF":
            stmts.append(self.statement())
        return ast.Program(statements=stmts, line=1, col=1)

    def statement(self) -> ast.Node:
        tok = self.peek()
        if tok.kind == "CAP":
            self.advance()
            cap_tok = self.expect("IDENT", "Expected capability name (fs, net, exec)")
            self.match("SEMICOLON")
            return ast.CapStmt(capability=cap_tok.value, line=tok.line, col=tok.col)

        if tok.kind == "LET":
            self.advance()
            name_tok = self.expect("IDENT", "Expected variable name")
            self.expect("EQUAL", "Expected '=' after variable name")
            expr = self.expression()
            self.match("SEMICOLON")
            return ast.LetStmt(name=name_tok.value, expr=expr, line=tok.line, col=tok.col)

        if tok.kind == "PRINT":
            self.advance()
            if self.match("LPAREN"):
                expr = self.expression()
                self.expect("RPAREN", "Expected ')' after print argument")
            else:
                expr = self.expression()
            self.match("SEMICOLON")
            return ast.PrintStmt(expr=expr, line=tok.line, col=tok.col)

        if tok.kind == "RETURN":
            self.advance()
            expr = None
            if self.peek().kind not in ("SEMICOLON", "RBRACE", "EOF"):
                expr = self.expression()
            self.match("SEMICOLON")
            return ast.ReturnStmt(expr=expr, line=tok.line, col=tok.col)

        if tok.kind == "IF":
            return self.if_statement()

        if tok.kind == "FN":
            return self.fn_declaration()

        expr = self.expression()
        self.match("SEMICOLON")
        return ast.ExprStmt(expr=expr, line=tok.line, col=tok.col)

    def block(self) -> ast.Block:
        lbrace = self.expect("LBRACE", "Expected '{'")
        stmts = []
        while self.peek().kind not in ("RBRACE", "EOF"):
            stmts.append(self.statement())
        self.expect("RBRACE", "Expected '}'")
        return ast.Block(statements=stmts, line=lbrace.line, col=lbrace.col)

    def if_statement(self) -> ast.IfStmt:
        tok = self.advance()
        if self.match("LPAREN"):
            cond = self.expression()
            self.expect("RPAREN", "Expected ')' after if condition")
        else:
            cond = self.expression()
        then_b = self.block()
        else_b = None
        if self.match("ELSE"):
            else_b = self.block()
        return ast.IfStmt(condition=cond, then_branch=then_b, else_branch=else_b, line=tok.line, col=tok.col)

    def fn_declaration(self) -> ast.FnDecl:
        tok = self.advance()
        name_tok = self.expect("IDENT", "Expected function name")
        self.expect("LPAREN", "Expected '(' after function name")
        params: List[str] = []
        if self.peek().kind != "RPAREN":
            params.append(self.expect("IDENT", "Expected parameter name").value)
            while self.match("COMMA"):
                params.append(self.expect("IDENT", "Expected parameter name").value)
        self.expect("RPAREN", "Expected ')' after parameter list")
        body = self.block()
        return ast.FnDecl(name=name_tok.value, params=params, body=body, line=tok.line, col=tok.col)

    def expression(self) -> ast.Node:
        return self.equality()

    def equality(self) -> ast.Node:
        node = self.comparison()
        while self.peek().kind in ("EQEQ", "BANGEQ"):
            op = self.advance()
            right = self.comparison()
            node = ast.BinaryOp(op=op.value, left=node, right=right, line=op.line, col=op.col)
        return node

    def comparison(self) -> ast.Node:
        node = self.term()
        while self.peek().kind in ("LT", "GT", "LTEQ", "GTEQ"):
            op = self.advance()
            right = self.term()
            node = ast.BinaryOp(op=op.value, left=node, right=right, line=op.line, col=op.col)
        return node

    def term(self) -> ast.Node:
        node = self.factor()
        while self.peek().kind in ("PLUS", "MINUS"):
            op = self.advance()
            right = self.factor()
            node = ast.BinaryOp(op=op.value, left=node, right=right, line=op.line, col=op.col)
        return node

    def factor(self) -> ast.Node:
        node = self.unary()
        while self.peek().kind in ("STAR", "SLASH"):
            op = self.advance()
            right = self.unary()
            node = ast.BinaryOp(op=op.value, left=node, right=right, line=op.line, col=op.col)
        return node

    def unary(self) -> ast.Node:
        if self.peek().kind == "MINUS":
            op = self.advance()
            return ast.UnaryOp(op="-", operand=self.unary(), line=op.line, col=op.col)
        return self.primary()

    def primary(self) -> ast.Node:
        tok = self.peek()

        if tok.kind == "NUMBER":
            self.advance()
            val = float(tok.value) if "." in tok.value else int(tok.value)
            return ast.Literal(value=val, line=tok.line, col=tok.col)

        if tok.kind == "STRING":
            self.advance()
            return ast.Literal(value=tok.value, line=tok.line, col=tok.col)

        if tok.kind == "TRUE":
            self.advance()
            return ast.Literal(value=True, line=tok.line, col=tok.col)

        if tok.kind == "FALSE":
            self.advance()
            return ast.Literal(value=False, line=tok.line, col=tok.col)

        if tok.kind == "TAINTED":
            self.advance()
            self.expect("LPAREN", "Expected '(' after tainted")
            expr = self.expression()
            self.expect("RPAREN", "Expected ')' after tainted argument")
            return ast.TaintExpr(expr=expr, line=tok.line, col=tok.col)

        if tok.kind == "SANITIZE":
            self.advance()
            self.expect("LPAREN", "Expected '(' after sanitize")
            expr = self.expression()
            self.expect("RPAREN", "Expected ')' after sanitize argument")
            return ast.SanitizeExpr(expr=expr, line=tok.line, col=tok.col)

        if tok.kind == "FFI_CALL":
            self.advance()
            self.expect("LPAREN", "Expected '(' after ffi_call")
            target_tok = self.expect("STRING", "Expected target symbol string in ffi_call")
            args: List[ast.Node] = []
            while self.match("COMMA"):
                args.append(self.expression())
            self.expect("RPAREN", "Expected ')' after ffi_call arguments")
            return ast.FfiCallExpr(target=target_tok.value, args=args, line=tok.line, col=tok.col)

        if tok.kind == "IDENT":
            self.advance()
            if self.match("LPAREN"):
                args = []
                if self.peek().kind != "RPAREN":
                    args.append(self.expression())
                    while self.match("COMMA"):
                        args.append(self.expression())
                self.expect("RPAREN", "Expected ')' after function arguments")
                return ast.CallExpr(name=tok.value, args=args, line=tok.line, col=tok.col)
            return ast.Identifier(name=tok.value, line=tok.line, col=tok.col)

        if tok.kind == "LPAREN":
            self.advance()
            expr = self.expression()
            self.expect("RPAREN", "Expected ')' after expression")
            return expr

        raise ParseError(f"Unexpected token {tok.kind} ({tok.value!r}) at {tok.line}:{tok.col}")


def parse_source(source: str) -> ast.Program:
    return Parser(tokenize(source)).parse()
