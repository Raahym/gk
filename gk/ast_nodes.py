from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple


@dataclass
class Node:
    line: int = 0
    col: int = 0


@dataclass
class Program(Node):
    statements: List[Node] = field(default_factory=list)


@dataclass
class CapStmt(Node):
    capability: str = ""


@dataclass
class LetStmt(Node):
    name: str = ""
    expr: Optional[Node] = None


@dataclass
class AssignStmt(Node):
    name: str = ""
    expr: Optional[Node] = None


@dataclass
class IndexAssignStmt(Node):
    target: Optional[Node] = None
    index: Optional[Node] = None
    expr: Optional[Node] = None


@dataclass
class PrintStmt(Node):
    expr: Optional[Node] = None


@dataclass
class ReturnStmt(Node):
    expr: Optional[Node] = None


@dataclass
class BreakStmt(Node):
    pass


@dataclass
class ContinueStmt(Node):
    pass


@dataclass
class Block(Node):
    statements: List[Node] = field(default_factory=list)


@dataclass
class IfStmt(Node):
    condition: Optional[Node] = None
    then_branch: Optional[Block] = None
    else_branch: Optional[Block] = None


@dataclass
class WhileStmt(Node):
    condition: Optional[Node] = None
    body: Optional[Block] = None


@dataclass
class ForStmt(Node):
    var_name: str = ""
    iterable: Optional[Node] = None
    body: Optional[Block] = None


@dataclass
class FnDecl(Node):
    name: str = ""
    params: List[str] = field(default_factory=list)
    body: Optional[Block] = None


@dataclass
class ExprStmt(Node):
    expr: Optional[Node] = None


@dataclass
class BinaryOp(Node):
    op: str = ""
    left: Optional[Node] = None
    right: Optional[Node] = None


@dataclass
class UnaryOp(Node):
    op: str = ""
    operand: Optional[Node] = None


@dataclass
class CallExpr(Node):
    name: str = ""
    args: List[Node] = field(default_factory=list)


@dataclass
class TaintExpr(Node):
    expr: Optional[Node] = None
    origin: str = "external"


@dataclass
class SanitizeExpr(Node):
    expr: Optional[Node] = None


@dataclass
class FfiCallExpr(Node):
    target: str = ""
    args: List[Node] = field(default_factory=list)


@dataclass
class ArrayLiteral(Node):
    elements: List[Node] = field(default_factory=list)


@dataclass
class MapLiteral(Node):
    entries: List[Tuple[Node, Node]] = field(default_factory=list)


@dataclass
class IndexExpr(Node):
    target: Optional[Node] = None
    index: Optional[Node] = None


@dataclass
class Identifier(Node):
    name: str = ""


@dataclass
class Literal(Node):
    value: Any = None
