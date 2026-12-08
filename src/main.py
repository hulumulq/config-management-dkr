"""Compile a configuration from standard input into a TOML file."""

import argparse
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from .compiler import compile_toml
from .syntax import ConfigError


def write_output(path, text):
    """Replace the output only after the new file is complete."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(text.encode("utf-8"))
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    """Run the command, returning a status suitable for a shell."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, required=True,
                        help="путь выходного файла TOML")
    options = parser.parse_args(argv)
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        write_output(options.output, compile_toml(source))
    except (ConfigError, OSError, UnicodeError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
