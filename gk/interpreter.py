from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set
from . import ast_nodes as ast
from .ffi_bridge import call_foreign


class GkRuntimeError(RuntimeError):
    pass


class SecurityError(GkRuntimeError):
    pass


class _ReturnSignal(Exception):
    def __init__(self, value: "GkValue"):
        self.value = value


@dataclass
class GkValue:
    value: Any
    tainted: bool = False
    origin: Optional[str] = None

    def __str__(self) -> str:
        return str(self.value)


class Interpreter:
    def __init__(self):
        self.globals: Dict[str, GkValue] = {}
        self.functions: Dict[str, ast.FnDecl] = {}
        self.capabilities: Set[str] = set()
        self.output: List[str] = []

    def run(self, program: ast.Program) -> List[str]:
        self.output = []
        for stmt in program.statements:
            self.exec_stmt(stmt, self.globals)
        return self.output

    def exec_stmt(self, stmt: ast.Node, env: Dict[str, GkValue]) -> None:
        if isinstance(stmt, ast.CapStmt):
            self.capabilities.add(stmt.capability)
            return

        if isinstance(stmt, ast.LetStmt):
            env[stmt.name] = self.eval_expr(stmt.expr, env)
            return

        if isinstance(stmt, ast.PrintStmt):
            val = self.eval_expr(stmt.expr, env)
            tag = " [tainted]" if val.tainted else ""
            line = f"{val.value}{tag}"
            self.output.append(line)
            return

        if isinstance(stmt, ast.ReturnStmt):
            val = self.eval_expr(stmt.expr, env) if stmt.expr is not None else GkValue(None)
            raise _ReturnSignal(val)

        if isinstance(stmt, ast.FnDecl):
            self.functions[stmt.name] = stmt
            return

        if isinstance(stmt, ast.IfStmt):
            cond = self.eval_expr(stmt.condition, env)
            if cond.value:
                self.exec_block(stmt.then_branch, env)
            elif stmt.else_branch is not None:
                self.exec_block(stmt.else_branch, env)
            return

        if isinstance(stmt, ast.ExprStmt):
            self.eval_expr(stmt.expr, env)
            return

        raise GkRuntimeError(f"Unsupported statement: {type(stmt).__name__}")

    def exec_block(self, block: ast.Block, env: Dict[str, GkValue]) -> None:
        for stmt in block.statements:
            self.exec_stmt(stmt, env)

    def _require_cap(self, cap: str, sink: str) -> None:
        if cap not in self.capabilities:
            raise SecurityError(
                f"Capability '{cap}' required before calling '{sink}'. Add 'cap {cap}' to grant it."
            )

    def _reject_tainted(self, val: GkValue, sink: str) -> None:
        if val.tainted:
            raise SecurityError(
                f"Tainted value blocked at sink '{sink}' (origin: {val.origin or 'external'}). Use sanitize(...) first."
            )

    def eval_expr(self, expr: ast.Node, env: Dict[str, GkValue]) -> GkValue:
        if isinstance(expr, ast.Literal):
            return GkValue(expr.value, tainted=False)

        if isinstance(expr, ast.Identifier):
            if expr.name in env:
                return env[expr.name]
            if expr.name in self.globals:
                return self.globals[expr.name]
            raise GkRuntimeError(f"Undefined variable '{expr.name}' at {expr.line}:{expr.col}")

        if isinstance(expr, ast.TaintExpr):
            inner = self.eval_expr(expr.expr, env)
            return GkValue(inner.value, tainted=True, origin=expr.origin)

        if isinstance(expr, ast.SanitizeExpr):
            inner = self.eval_expr(expr.expr, env)
            return GkValue(inner.value, tainted=False, origin=None)

        if isinstance(expr, ast.FfiCallExpr):
            args = [self.eval_expr(a, env).value for a in expr.args]
            result = call_foreign(expr.target, *args)
            return GkValue(result, tainted=True, origin=f"ffi:{expr.target}")

        if isinstance(expr, ast.UnaryOp):
            operand = self.eval_expr(expr.operand, env)
            if expr.op == "-":
                return GkValue(-operand.value, tainted=operand.tainted, origin=operand.origin)
            raise GkRuntimeError(f"Unknown unary operator: {expr.op}")

        if isinstance(expr, ast.BinaryOp):
            left = self.eval_expr(expr.left, env)
            right = self.eval_expr(expr.right, env)
            tainted = left.tainted or right.tainted
            origin = left.origin if left.tainted else right.origin
            op = expr.op
            if op == "+":
                if isinstance(left.value, str) or isinstance(right.value, str):
                    return GkValue(f"{left.value}{right.value}", tainted=tainted, origin=origin)
                return GkValue(left.value + right.value, tainted=tainted, origin=origin)
            if op == "-":
                return GkValue(left.value - right.value, tainted=tainted, origin=origin)
            if op == "*":
                return GkValue(left.value * right.value, tainted=tainted, origin=origin)
            if op == "/":
                return GkValue(left.value / right.value, tainted=tainted, origin=origin)
            if op == "==":
                return GkValue(left.value == right.value, tainted=tainted, origin=origin)
            if op == "!=":
                return GkValue(left.value != right.value, tainted=tainted, origin=origin)
            if op == "<":
                return GkValue(left.value < right.value, tainted=tainted, origin=origin)
            if op == ">":
                return GkValue(left.value > right.value, tainted=tainted, origin=origin)
            if op == "<=":
                return GkValue(left.value <= right.value, tainted=tainted, origin=origin)
            if op == ">=":
                return GkValue(left.value >= right.value, tainted=tainted, origin=origin)
            raise GkRuntimeError(f"Unknown operator: {op}")

        if isinstance(expr, ast.CallExpr):
            args = [self.eval_expr(a, env) for a in expr.args]
            return self.call_function(expr.name, args)

        raise GkRuntimeError(f"Unsupported expression: {type(expr).__name__}")

    def call_function(self, name: str, args: List[GkValue]) -> GkValue:
        # Built-in privileged sinks (simulated safely in v0.1)
        if name == "exec":
            self._require_cap("exec", "exec")
            self._reject_tainted(args[0], "exec")
            return GkValue(f"[sim:exec] {args[0].value}", tainted=False)

        if name == "read_file":
            self._require_cap("fs", "read_file")
            self._reject_tainted(args[0], "read_file")
            return GkValue(f"[sim:read_file] {args[0].value}", tainted=True, origin="fs")

        if name == "http_get":
            self._require_cap("net", "http_get")
            self._reject_tainted(args[0], "http_get")
            return GkValue(f"[sim:http_get] {args[0].value}", tainted=True, origin="net")

        if name == "is_tainted":
            return GkValue(bool(args[0].tainted), tainted=False)

        if name in self.functions:
            fn = self.functions[name]
            if len(args) != len(fn.params):
                raise GkRuntimeError(f"{name}() expects {len(fn.params)} args, got {len(args)}")
            local_env = dict(self.globals)
            for p, a in zip(fn.params, args):
                local_env[p] = a
            try:
                self.exec_block(fn.body, local_env)
            except _ReturnSignal as ret:
                return ret.value
            return GkValue(None)

        raise GkRuntimeError(f"Undefined function '{name}'")
