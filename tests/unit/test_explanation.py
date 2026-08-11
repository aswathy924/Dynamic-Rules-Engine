"""
Unit Tests for Explanation Mode
===============================

Tests for AST evaluation tracing, short-circuit trace generation, and ASCII tree formatting.
"""

from __future__ import annotations

from rules_engine import explain
from rules_engine.context import EvaluationContext
from rules_engine.explanation import Explainer, ExplanationTree
from rules_engine.lexer import Lexer
from rules_engine.parser import Parser


class TestExplanationMode:

    def test_simple_comparison_explanation(self):
        tree = explain("age >= 18", {"age": 20})
        assert isinstance(tree, ExplanationTree)
        assert tree.final_result is True
        assert tree.root.result is True
        assert tree.root.detail == "20 >= 18"
        assert len(tree.root.children) == 2  # Variable(age) and Literal(18)

    def test_and_both_evaluated(self):
        tree = explain('age >= 18 AND country == "India"', {"age": 20, "country": "India"})
        assert tree.final_result is True
        assert tree.root.expression == "AND"
        assert len(tree.root.children) == 2
        assert tree.root.children[0].skipped is False
        assert tree.root.children[1].skipped is False

    def test_and_short_circuited(self):
        tree = explain('age >= 18 AND country == "India"', {"age": 15, "country": "India"})
        assert tree.final_result is False
        assert tree.root.expression == "AND"
        assert tree.root.children[0].result is False
        assert tree.root.children[1].skipped is True
        assert "Short-circuited" in tree.root.children[1].detail

    def test_or_short_circuited(self):
        tree = explain('age >= 18 OR country == "India"', {"age": 20, "country": "USA"})
        assert tree.final_result is True
        assert tree.root.expression == "OR"
        assert tree.root.children[0].result is True
        assert tree.root.children[1].skipped is True

    def test_ascii_tree_formatting(self):
        tree = explain('age >= 18 AND country == "India"', {"age": 20, "country": "USA"})
        formatted_ascii = tree.format_ascii(use_unicode=False)
        assert "AND" in formatted_ascii
        assert "Final result => False" in formatted_ascii
        assert "|--" in formatted_ascii or "+--" in formatted_ascii

        formatted_unicode = tree.format_ascii(use_unicode=True)
        assert "├──" in formatted_unicode or "└──" in formatted_unicode

    def test_to_dict(self):
        tree = explain("verified == true", {"verified": True})
        d = tree.to_dict()
        assert d["final_result"] is True
        assert "tree" in d
        assert d["tree"]["expression"] is not None
