"""Verify evaluation and decode its output with a standard TOML parser."""

import tomllib
import unittest

from src.compiler import compile_toml
from src.syntax import ConfigError


class CompilerTests(unittest.TestCase):
    """Check values, arithmetic and diagnostic conditions."""

    def test_declarations_and_references(self):
        """Resolve earlier definitions, including nested array values."""
        source = """
            const base = +2
            const values = { {0. -1.}. ^(base 3 pow()). {}. }
            const alias = ^(values)
            const difference = ^(base 3 - 4 +)
        """
        result = tomllib.loads(compile_toml(source))
        self.assertEqual(result["base"], 2)
        self.assertEqual(result["values"], [[0, -1], 8, []])
        self.assertEqual(result["alias"], result["values"])
        self.assertEqual(result["difference"], 3)

    def test_top_level_values(self):
        """Export anonymous values under the name value."""
        for source, expected in (("-0", 0), ("{}", []), ("{1.-2}", [1, -2]),
                                 ("^(2 3 +)", 5)):
            with self.subTest(source=source):
                self.assertEqual(
                    tomllib.loads(compile_toml(source)), {"value": expected}
                )

    def test_integer_boundaries(self):
        """Keep exact signed 64-bit values and reject overflow."""
        for number in (-(2**63), 2**63 - 1):
            self.assertEqual(
                tomllib.loads(compile_toml(str(number)))["value"],
                number,
            )
        for source in ("9223372036854775808", "^(2 63 pow())",
                       "^(2 10000000 pow())", "^(9223372036854775807 1 +)"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "int64"):
                    compile_toml(source)

    def test_pow_edge_cases(self):
        """Support zero exponent and reject a negative exponent."""
        self.assertEqual(tomllib.loads(compile_toml("^(9 0 pow())")),
                         {"value": 1})
        self.assertEqual(tomllib.loads(compile_toml("^(-1 63 pow())")),
                         {"value": -1})
        with self.assertRaisesRegex(ConfigError, "неотрицательную"):
            compile_toml("^(2 -1 pow())")

    def test_invalid_postfix_and_bindings(self):
        """Report bad stack shape, references, duplicates and operand types."""
        cases = {
            "^(1 +)": "два операнда",
            "^(1 2)": "одно значение",
            "^(x)": "не определена",
            "const a = ^(b) const b = 5": "не определена",
            "const list = {} const x = ^(list 1 +)": "целыми числами",
            "const a = 1 const a = 2": "повторное",
        }
        for source, message in cases.items():
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    compile_toml(source)
