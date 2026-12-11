from dataclasses import dataclass

from .tokens import Token


class ASTNode:
    pass


@dataclass(frozen=True)
class Block(ASTNode):
    statements: list[ASTNode]


@dataclass(frozen=True)
class Assign(ASTNode):
    var: "Var"
    expr: ASTNode


@dataclass(frozen=True)
class Var(ASTNode):
    token: Token


@dataclass(frozen=True)
class Num(ASTNode):
    token: Token


@dataclass(frozen=True)
class BinOp(ASTNode):
    left: ASTNode
    op: Token
    right: ASTNode


@dataclass(frozen=True)
class UnaryOp(ASTNode):
    op: Token
    expr: ASTNode


@dataclass(frozen=True)
class NoOp(ASTNode):
    pass

@dataclass()
class Print(ASTNode):
    expr: ASTNode