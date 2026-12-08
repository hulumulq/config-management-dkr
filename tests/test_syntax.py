"""Grammar tests for declarations, arrays and postfix expressions."""

import unittest

from src.syntax import ConfigError, parse


class GrammarTests(unittest.TestCase):
    """Cover valid constructs and malformed input."""

    def test_nested_constructs(self):
        """Parse nested arrays and an embedded postfix expression."""
        tree = parse("const values = { {+1. -2.}. ^(2 3 pow()). }")
        self.assertEqual(tree.data, "document")
        self.assertEqual(len(list(tree.find_data("array"))), 2)
        self.assertEqual(len(list(tree.find_data("power"))), 1)

    def test_scalar_and_empty_array(self):
        """Allow scalar values and empty arrays as entire documents."""
        for value in ("-0", "+7", "{}"):
            with self.subTest(value=value):
                self.assertEqual(parse(value).data, "standalone")

    def test_invalid_syntax(self):
        """Reject invalid names, leading zeros and missing delimiters."""
        for value in ("", "01", "{1 2}", "{1.", "const 9x = 1", "^()"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ConfigError, "строка.*столбец"):
                    parse(value)

    def test_failure_points_to_wrong_line(self):
        """Report the location of the actual offending token."""
        with self.assertRaisesRegex(ConfigError, "строка 2, столбец"):
            parse("const first = 1\nconst second = ?")
