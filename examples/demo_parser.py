"""Quick demo: see the parser build AST trees from expressions."""

from rules_engine.ast import (
    ASTNode,
    ComparisonNode,
    GroupNode,
    LiteralNode,
    LogicalNode,
    MembershipNode,
    NotNode,
    StringOpNode,
    VariableNode,
)
from rules_engine.lexer import Lexer
from rules_engine.parser import Parser


def print_ast(node: ASTNode, indent: int = 0) -> None:
    """Recursively print an AST tree with indentation."""
    prefix = "  " * indent

    if isinstance(node, LiteralNode):
        print(f"{prefix}Literal({node.value!r})")
    elif isinstance(node, VariableNode):
        print(f"{prefix}Variable({node.name})")
    elif isinstance(node, ComparisonNode):
        print(f"{prefix}Comparison({node.operator})")
        print_ast(node.left, indent + 1)
        print_ast(node.right, indent + 1)
    elif isinstance(node, LogicalNode):
        print(f"{prefix}{node.operator}")
        print_ast(node.left, indent + 1)
        print_ast(node.right, indent + 1)
    elif isinstance(node, NotNode):
        print(f"{prefix}NOT")
        print_ast(node.operand, indent + 1)
    elif isinstance(node, MembershipNode):
        print(f"{prefix}IN")
        print_ast(node.target, indent + 1)
        print(f"{prefix}  [")
        for v in node.values:
            print_ast(v, indent + 2)
        print(f"{prefix}  ]")
    elif isinstance(node, StringOpNode):
        print(f"{prefix}StringOp({node.operator})")
        print_ast(node.left, indent + 1)
        print_ast(node.right, indent + 1)
    elif isinstance(node, GroupNode):
        print(f"{prefix}Group")
        print_ast(node.expression, indent + 1)


expressions = [
    'age >= 18 AND country == "India"',
    "age < 18 OR NOT verified",
    'country IN ["India", "USA", "UK"]',
    'name CONTAINS "John"',
    '(age >= 18 AND verified == true) OR account_type == "premium"',
    'NOT age >= 18 OR country == "India" AND verified',
]

for expr in expressions:
    print(f"\n{'='*60}")
    print(f"Expression: {expr}")
    print(f"{'='*60}")

    tokens = Lexer(expr).tokenize()
    ast = Parser(tokens).parse()
    print_ast(ast)
