"""Evaluate the parsed source and emit TOML integers and arrays."""

from operator import add, sub

from lark import Transformer_NonRecursive
from lark.exceptions import VisitError

from .syntax import ConfigError, parse

MIN_INT = -(1 << 63)
MAX_INT = (1 << 63) - 1
MAX_POWER_EXPONENT = MAX_INT.bit_length()
OPERATOR_ARITY = 2


def integer64(number):
    """Check that the integer can be represented in TOML 1.0."""
    if not MIN_INT <= number <= MAX_INT:
        raise ConfigError("Число выходит за диапазон int64 в TOML.")
    return number


def power(base, exponent):
    """Evaluate nonnegative integer powers without huge intermediates."""
    if exponent < 0:
        raise ConfigError("pow() требует неотрицательную степень.")
    if abs(base) > 1 and exponent > MAX_POWER_EXPONENT:
        raise ConfigError("Результат pow() выходит за диапазон int64.")
    return pow(base, exponent)


OPERATIONS = {"+": add, "-": sub, "pow()": power}


class Evaluate(Transformer_NonRecursive):
    """Resolve declarations in document order and evaluate postfix stacks."""

    def __init__(self):
        """Start with an empty symbol table for this document."""
        super().__init__()
        self.constants = {}

    def integer(self, children):
        """Read a decimal integer from its token."""
        token = children[0]
        try:
            return integer64(int(token))
        except ValueError:
            raise ConfigError(
                f"Строка {token.line}: число выходит за диапазон int64."
            ) from None

    def reference(self, children):
        """Look up a previously declared constant."""
        token = children[0]
        name = str(token)
        if name not in self.constants:
            raise ConfigError(
                f"Строка {token.line}: константа «{name}» не определена."
            )
        return self.constants[name]

    def array(self, children):
        """Preserve array order and nesting."""
        return list(children)

    def add(self, _children):
        """Return the addition operator."""
        return "+"

    def subtract(self, _children):
        """Return the subtraction operator."""
        return "-"

    def power(self, _children):
        """Return the exponentiation operator."""
        return "pow()"

    def expression(self, terms):
        """Apply each operator to the last two entries in postfix order."""
        stack = []
        for term in terms:
            if isinstance(term, str):
                if len(stack) < OPERATOR_ARITY:
                    raise ConfigError(f"Для {term} нужны два операнда.")
                right = stack.pop()
                left = stack.pop()
                if not isinstance(left, int) or not isinstance(right, int):
                    raise ConfigError("Операнды должны быть целыми числами.")
                stack.append(integer64(OPERATIONS[term](left, right)))
            else:
                stack.append(term)
        if len(stack) != 1:
            raise ConfigError(
                "Постфиксное выражение должно дать одно значение."
            )
        return stack[0]

    def declaration(self, children):
        """Bind a unique name and return the corresponding TOML entry."""
        token, value = children
        name = str(token)
        if name in self.constants:
            raise ConfigError(
                f"Строка {token.line}: повторное объявление «{name}»."
            )
        self.constants[name] = value
        return name, value

    def document(self, entries):
        """Return the declared keys in their original order."""
        return dict(entries)

    def standalone(self, children):
        """Assign a TOML key to an anonymous root value."""
        return {"value": children[0]}


def toml_value(value):
    """Serialize supported scalar and array values recursively."""
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    return str(value)


def compile_toml(source):
    """Compile a configuration and normalize parser/evaluator errors."""
    try:
        values = Evaluate().transform(parse(source))
        return "".join(
            f"{key} = {toml_value(value)}\n" for key, value in values.items()
        )
    except VisitError as exc:
        if isinstance(exc.orig_exc, ConfigError):
            raise exc.orig_exc from None
        raise
    except RecursionError:
        raise ConfigError("Слишком большая вложенность массивов.") from None
