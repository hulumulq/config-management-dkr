"""Read the input using the variant 14 Lark grammar."""

from pathlib import Path

from lark import Lark, Tree
from lark.exceptions import UnexpectedInput

PARSER = Lark.open(
    Path(__file__).with_name("language.lark"),
    parser="lalr",
    propagate_positions=True,
)


class ConfigError(ValueError):
    """Invalid source program or value."""


def parse(source: str) -> Tree:
    """Parse a configuration and include source coordinates on failure."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as exc:
        lines = source.splitlines()
        location = f"строка {exc.line}, столбец {exc.column}"
        context = ""
        if 1 <= exc.line <= len(lines):
            context = f"\n{exc.get_context(source).strip(chr(10))}"
        raise ConfigError(f"Синтаксическая ошибка, {location}.{context}") \
            from None
