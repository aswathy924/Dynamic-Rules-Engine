
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExplanationNode:
    """A single node in an evaluation trace tree.

    Attributes:
        expression: String representation of the AST node / sub-expression.
        result: Evaluated result (boolean or literal value).
        detail: Human-readable detail (e.g. ``"20 >= 18 -> True"``).
        children: Sub-expression trace nodes.
        skipped: True if evaluation was skipped due to short-circuiting.
    """

    expression: str
    result: Any
    detail: str = ""
    children: list[ExplanationNode] = field(default_factory=list)
    skipped: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert explanation node and its children into a dictionary."""
        res: dict[str, Any] = {
            "expression": self.expression,
            "result": self.result,
            "detail": self.detail,
            "skipped": self.skipped,
        }
        if self.children:
            res["children"] = [child.to_dict() for child in self.children]
        return res


@dataclass
class ExplanationTree:
    """Complete evaluation trace tree.

    Attributes:
        root: The root :class:`ExplanationNode`.
        final_result: Overall boolean evaluation result.
    """

    root: ExplanationNode
    final_result: bool

    def format_ascii(self, use_unicode: bool = False) -> str:
        """Format explanation tree as a visual tree string.

        Args:
            use_unicode: If True, uses unicode box-drawing characters (├──, └──).
                Defaults to False for cross-platform terminal compatibility.

        Example output::

            AND => True
            |-- Variable(age) [20] => 20
            +-- Variable(country) ['India'] => India
        """
        lines: list[str] = []

        b_branch = "├── " if use_unicode else "|-- "
        b_last = "└── " if use_unicode else "+-- "
        b_pipe = "│   " if use_unicode else "|   "
        b_space = "    "

        def _render_node(node: ExplanationNode, prefix: str = "", is_last: bool = True, is_root: bool = False) -> None:
            if is_root:
                status = "SKIPPED" if node.skipped else f"{node.result}"
                detail_str = f" [{node.detail}]" if node.detail else ""
                lines.append(f"{node.expression}{detail_str} => {status}")
            else:
                branch = b_last if is_last else b_branch
                status = "SKIPPED" if node.skipped else f"{node.result}"
                detail_str = f" [{node.detail}]" if node.detail else ""
                lines.append(f"{prefix}{branch}{node.expression}{detail_str} => {status}")

            child_prefix = prefix + (b_space if is_last else b_pipe)
            for idx, child in enumerate(node.children):
                _render_node(
                    child,
                    prefix=child_prefix if not is_root else "",
                    is_last=(idx == len(node.children) - 1),
                    is_root=False,
                )

        _render_node(self.root, is_root=True)
        lines.append(f"\nFinal result => {self.final_result}")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """Convert entire explanation tree to a dictionary."""
        return {
            "final_result": self.final_result,
            "tree": self.root.to_dict(),
        }
