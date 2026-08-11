"""
Parser Unit Tests
=================

Comprehensive tests for the recursive-descent parser covering:

- Literal parsing
- Variable parsing
- Comparison expressions
- Logical AND/OR
- NOT (unary)
- Operator precedence
- Parenthesized grouping
- Membership (IN) expressions
- String operations (CONTAINS, STARTS_WITH, ENDS_WITH)
- Complex nested expressions
- Error handling (syntax errors)
"""

from __future__ import annotations

import pytest

from rules_engine.ast import (
    ComparisonNode,
    GroupNode,
    LiteralNode,
    LogicalNode,
    MembershipNode,
    NotNode,
    StringOpNode,
    VariableNode,
)
from rules_engine.exceptions import ParserError


# =====================================================================
# 1. Literals
# =====================================================================

class TestLiteralParsing:

    def test_integer(self, parse):
        ast = parse("42")
        assert isinstance(ast, LiteralNode)
        assert ast.value == 42

    def test_float(self, parse):
        ast = parse("3.14")
        assert isinstance(ast, LiteralNode)
        assert ast.value == 3.14

    def test_string(self, parse):
        ast = parse('"hello"')
        assert isinstance(ast, LiteralNode)
        assert ast.value == "hello"

    def test_true(self, parse):
        ast = parse("true")
        assert isinstance(ast, LiteralNode)
        assert ast.value is True

    def test_false(self, parse):
        ast = parse("false")
        assert isinstance(ast, LiteralNode)
        assert ast.value is False

    def test_null(self, parse):
        ast = parse("null")
        assert isinstance(ast, LiteralNode)
        assert ast.value is None


# =====================================================================
# 2. Variables
# =====================================================================

class TestVariableParsing:

    def test_simple_variable(self, parse):
        ast = parse("age")
        assert isinstance(ast, VariableNode)
        assert ast.name == "age"

    def test_dotted_variable(self, parse):
        ast = parse("user.age")
        assert isinstance(ast, VariableNode)
        assert ast.name == "user.age"

    def test_deeply_dotted_variable(self, parse):
        ast = parse("user.address.country")
        assert isinstance(ast, VariableNode)
        assert ast.name == "user.address.country"


# =====================================================================
# 3. Comparisons
# =====================================================================

class TestComparisonParsing:

    @pytest.mark.parametrize("op", ["==", "!=", ">", "<", ">=", "<="])
    def test_all_comparison_operators(self, parse, op):
        ast = parse(f"age {op} 18")
        assert isinstance(ast, ComparisonNode)
        assert ast.operator == op
        assert isinstance(ast.left, VariableNode)
        assert ast.left.name == "age"
        assert isinstance(ast.right, LiteralNode)
        assert ast.right.value == 18

    def test_string_comparison(self, parse):
        ast = parse('country == "India"')
        assert isinstance(ast, ComparisonNode)
        assert ast.operator == "=="
        assert isinstance(ast.right, LiteralNode)
        assert ast.right.value == "India"

    def test_boolean_comparison(self, parse):
        ast = parse("verified == true")
        assert isinstance(ast, ComparisonNode)
        assert isinstance(ast.right, LiteralNode)
        assert ast.right.value is True

    def test_null_comparison(self, parse):
        ast = parse("value != null")
        assert isinstance(ast, ComparisonNode)
        assert ast.operator == "!="
        assert ast.right.value is None


# =====================================================================
# 4. Logical AND / OR
# =====================================================================

class TestLogicalParsing:

    def test_simple_and(self, parse):
        ast = parse("a AND b")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, VariableNode)
        assert ast.left.name == "a"
        assert isinstance(ast.right, VariableNode)
        assert ast.right.name == "b"

    def test_simple_or(self, parse):
        ast = parse("a OR b")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"

    def test_and_is_left_associative(self, parse):
        """a AND b AND c → AND(AND(a, b), c)"""
        ast = parse("a AND b AND c")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        # Right should be 'c'
        assert isinstance(ast.right, VariableNode)
        assert ast.right.name == "c"
        # Left should be AND(a, b)
        assert isinstance(ast.left, LogicalNode)
        assert ast.left.operator == "AND"
        assert isinstance(ast.left.left, VariableNode)
        assert ast.left.left.name == "a"

    def test_or_is_left_associative(self, parse):
        """a OR b OR c → OR(OR(a, b), c)"""
        ast = parse("a OR b OR c")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        assert isinstance(ast.left, LogicalNode)

    def test_and_with_comparisons(self, parse):
        ast = parse('age >= 18 AND country == "India"')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, ComparisonNode)
        assert isinstance(ast.right, ComparisonNode)


# =====================================================================
# 5. NOT
# =====================================================================

class TestNotParsing:

    def test_simple_not(self, parse):
        ast = parse("NOT verified")
        assert isinstance(ast, NotNode)
        assert isinstance(ast.operand, VariableNode)
        assert ast.operand.name == "verified"

    def test_double_not(self, parse):
        """NOT NOT a → NotNode(NotNode(a))"""
        ast = parse("NOT NOT a")
        assert isinstance(ast, NotNode)
        assert isinstance(ast.operand, NotNode)
        assert isinstance(ast.operand.operand, VariableNode)

    def test_not_with_comparison(self, parse):
        """NOT age >= 18 → NOT(age >= 18)"""
        ast = parse("NOT age >= 18")
        assert isinstance(ast, NotNode)
        assert isinstance(ast.operand, ComparisonNode)
        assert ast.operand.operator == ">="


# =====================================================================
# 6. Operator precedence
# =====================================================================

class TestPrecedence:

    def test_and_binds_tighter_than_or(self, parse):
        """a OR b AND c → OR(a, AND(b, c))"""
        ast = parse("a OR b AND c")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        assert isinstance(ast.left, VariableNode)
        assert ast.left.name == "a"
        assert isinstance(ast.right, LogicalNode)
        assert ast.right.operator == "AND"

    def test_not_binds_tighter_than_and(self, parse):
        """NOT a AND b → AND(NOT(a), b)"""
        ast = parse("NOT a AND b")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, NotNode)
        assert isinstance(ast.right, VariableNode)

    def test_not_binds_tighter_than_or(self, parse):
        """NOT a OR b → OR(NOT(a), b)"""
        ast = parse("NOT a OR b")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        assert isinstance(ast.left, NotNode)

    def test_complex_precedence(self, parse):
        """NOT age >= 18 OR country == "India" AND verified
           → OR(NOT(age >= 18), AND(country == "India", verified))
        """
        ast = parse('NOT age >= 18 OR country == "India" AND verified')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        # Left: NOT(age >= 18)
        assert isinstance(ast.left, NotNode)
        assert isinstance(ast.left.operand, ComparisonNode)
        # Right: AND(country == "India", verified)
        assert isinstance(ast.right, LogicalNode)
        assert ast.right.operator == "AND"

    def test_comparison_in_and(self, parse):
        """age >= 18 AND age <= 65 → AND(age >= 18, age <= 65)"""
        ast = parse("age >= 18 AND age <= 65")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, ComparisonNode)
        assert ast.left.operator == ">="
        assert isinstance(ast.right, ComparisonNode)
        assert ast.right.operator == "<="


# =====================================================================
# 7. Parenthesized grouping
# =====================================================================

class TestParentheses:

    def test_simple_grouping(self, parse):
        ast = parse("(age >= 18)")
        assert isinstance(ast, GroupNode)
        assert isinstance(ast.expression, ComparisonNode)

    def test_parens_override_precedence(self, parse):
        """(a OR b) AND c → AND(Group(OR(a, b)), c)"""
        ast = parse("(a OR b) AND c")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, GroupNode)
        assert isinstance(ast.left.expression, LogicalNode)
        assert ast.left.expression.operator == "OR"

    def test_nested_parens(self, parse):
        """((a)) → GroupNode(GroupNode(VariableNode(a)))"""
        ast = parse("((a))")
        assert isinstance(ast, GroupNode)
        assert isinstance(ast.expression, GroupNode)
        assert isinstance(ast.expression.expression, VariableNode)

    def test_complex_with_parens(self, parse):
        """(age >= 18 AND country == "India") OR verified == true"""
        ast = parse('(age >= 18 AND country == "India") OR verified == true')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        assert isinstance(ast.left, GroupNode)
        assert isinstance(ast.left.expression, LogicalNode)


# =====================================================================
# 8. Membership (IN)
# =====================================================================

class TestMembershipParsing:

    def test_in_with_strings(self, parse):
        ast = parse('country IN ["India", "USA", "UK"]')
        assert isinstance(ast, MembershipNode)
        assert isinstance(ast.target, VariableNode)
        assert ast.target.name == "country"
        assert len(ast.values) == 3
        assert all(isinstance(v, LiteralNode) for v in ast.values)
        assert ast.values[0].value == "India"
        assert ast.values[1].value == "USA"
        assert ast.values[2].value == "UK"

    def test_in_with_numbers(self, parse):
        ast = parse("status IN [1, 2, 3]")
        assert isinstance(ast, MembershipNode)
        assert len(ast.values) == 3
        assert ast.values[0].value == 1

    def test_in_with_single_element(self, parse):
        ast = parse('x IN ["only"]')
        assert isinstance(ast, MembershipNode)
        assert len(ast.values) == 1

    def test_in_with_empty_list(self, parse):
        ast = parse("x IN []")
        assert isinstance(ast, MembershipNode)
        assert len(ast.values) == 0

    def test_in_combined_with_and(self, parse):
        ast = parse('country IN ["India", "USA"] AND age >= 18')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, MembershipNode)
        assert isinstance(ast.right, ComparisonNode)


# =====================================================================
# 9. String operations
# =====================================================================

class TestStringOpParsing:

    def test_contains(self, parse):
        ast = parse('name CONTAINS "John"')
        assert isinstance(ast, StringOpNode)
        assert ast.operator == "CONTAINS"
        assert isinstance(ast.left, VariableNode)
        assert ast.left.name == "name"
        assert isinstance(ast.right, LiteralNode)
        assert ast.right.value == "John"

    def test_starts_with(self, parse):
        ast = parse('email STARTS_WITH "admin"')
        assert isinstance(ast, StringOpNode)
        assert ast.operator == "STARTS_WITH"

    def test_ends_with(self, parse):
        ast = parse('email ENDS_WITH ".com"')
        assert isinstance(ast, StringOpNode)
        assert ast.operator == "ENDS_WITH"

    def test_string_op_combined_with_or(self, parse):
        ast = parse('name CONTAINS "John" OR name CONTAINS "Jane"')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        assert isinstance(ast.left, StringOpNode)
        assert isinstance(ast.right, StringOpNode)


# =====================================================================
# 10. Complex expressions
# =====================================================================

class TestComplexExpressions:

    def test_three_conditions_with_and(self, parse):
        ast = parse('age >= 18 AND country == "India" AND account_type == "premium"')
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        # Left: AND(age >= 18, country == "India")
        assert isinstance(ast.left, LogicalNode)
        # Right: account_type == "premium"
        assert isinstance(ast.right, ComparisonNode)

    def test_mixed_and_or_with_parens(self, parse):
        ast = parse("(a OR b) AND (c OR d)")
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "AND"
        assert isinstance(ast.left, GroupNode)
        assert isinstance(ast.right, GroupNode)

    def test_not_with_parenthesized_or(self, parse):
        """NOT (a OR b) → NOT(Group(OR(a, b)))"""
        ast = parse("NOT (a OR b)")
        assert isinstance(ast, NotNode)
        assert isinstance(ast.operand, GroupNode)
        assert isinstance(ast.operand.expression, LogicalNode)
        assert ast.operand.expression.operator == "OR"

    def test_full_featured_expression(self, parse):
        """A realistic expression combining many features."""
        expr = (
            '(age >= 18 AND country IN ["India", "USA"]) '
            'OR (name CONTAINS "admin" AND NOT banned)'
        )
        ast = parse(expr)
        assert isinstance(ast, LogicalNode)
        assert ast.operator == "OR"
        # Left group: age >= 18 AND country IN [...]
        assert isinstance(ast.left, GroupNode)
        left_inner = ast.left.expression
        assert isinstance(left_inner, LogicalNode)
        assert isinstance(left_inner.left, ComparisonNode)
        assert isinstance(left_inner.right, MembershipNode)
        # Right group: name CONTAINS "admin" AND NOT banned
        assert isinstance(ast.right, GroupNode)
        right_inner = ast.right.expression
        assert isinstance(right_inner, LogicalNode)
        assert isinstance(right_inner.left, StringOpNode)
        assert isinstance(right_inner.right, NotNode)

    def test_bare_variable_expression(self, parse):
        """A bare variable like 'verified' is valid (truthy check)."""
        ast = parse("verified")
        assert isinstance(ast, VariableNode)
        assert ast.name == "verified"

    def test_bare_true_expression(self, parse):
        """A bare 'true' literal is valid."""
        ast = parse("true")
        assert isinstance(ast, LiteralNode)
        assert ast.value is True


# =====================================================================
# 11. Error handling
# =====================================================================

class TestParserErrors:

    def test_empty_expression(self, parse):
        with pytest.raises(ParserError, match="Empty expression"):
            parse("")

    def test_missing_closing_paren(self, parse):
        with pytest.raises(ParserError, match="Expected RPAREN"):
            parse("(age >= 18")

    def test_unexpected_token_after_expression(self, parse):
        with pytest.raises(ParserError, match="Unexpected token after expression"):
            parse("age 18")

    def test_unexpected_closing_paren(self, parse):
        with pytest.raises(ParserError, match="Expected expression"):
            parse(")")

    def test_missing_right_operand_comparison(self, parse):
        with pytest.raises(ParserError, match="Expected expression"):
            parse("age >=")

    def test_missing_right_side_of_and(self, parse):
        with pytest.raises(ParserError, match="Expected expression"):
            parse("age >= 18 AND")

    def test_missing_right_side_of_or(self, parse):
        with pytest.raises(ParserError, match="Expected expression"):
            parse("a OR")

    def test_not_without_operand(self, parse):
        with pytest.raises(ParserError, match="Expected expression"):
            parse("NOT")

    def test_missing_closing_bracket(self, parse):
        with pytest.raises(ParserError, match="Expected RBRACKET"):
            parse('x IN ["a", "b"')

    def test_missing_opening_bracket_for_in(self, parse):
        with pytest.raises(ParserError, match="Expected LBRACKET"):
            parse("x IN 42")

    def test_error_includes_position(self):
        with pytest.raises(ParserError) as exc_info:
            from rules_engine.lexer import Lexer
            from rules_engine.parser import Parser
            tokens = Lexer("(age >= 18").tokenize()
            Parser(tokens).parse()
        error = exc_info.value
        assert error.line >= 1
        assert error.column >= 1

    def test_error_is_rules_engine_error(self):
        from rules_engine.exceptions import RulesEngineError
        with pytest.raises(RulesEngineError):
            from rules_engine.lexer import Lexer
            from rules_engine.parser import Parser
            tokens = Lexer("").tokenize()
            Parser(tokens).parse()


# =====================================================================
# 12. Standalone keyword as identifier edge case
# =====================================================================

class TestEdgeCases:

    def test_in_as_string_value(self, parse):
        """The string 'IN' should not confuse the parser."""
        ast = parse('country == "IN"')
        assert isinstance(ast, ComparisonNode)
        assert ast.right.value == "IN"

    def test_and_as_string_value(self, parse):
        ast = parse('op == "AND"')
        assert isinstance(ast, ComparisonNode)
        assert ast.right.value == "AND"
