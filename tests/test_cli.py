"""Execute the CLI and verify its file and process results."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest

ROOT = Path(__file__).resolve().parent.parent


class CliTests(unittest.TestCase):
    """Cover file output and failure behavior."""

    def execute(self, args, data=b""):
        """Launch the same module as the user-facing shell script."""
        return subprocess.run(
            [sys.executable, "-m", "src.main", *args],
            cwd=ROOT, input=data, capture_output=True, check=False,
        )

    def test_example_files(self):
        """Compile and structurally verify three independent configurations."""
        checks = {
            "telemetry": ("offsets", [[-2, 0], [2, 5]]),
            "warehouse": ("capacity_target", 136),
            "graphics": ("layer_depths", [3, 0, 8]),
        }
        with TemporaryDirectory() as directory:
            for name, (key, value) in checks.items():
                source = ROOT / "examples" / f"{name}.conf"
                target = Path(directory) / f"{name}.toml"
                with self.subTest(example=name):
                    run = self.execute(
                        ["--output", target], source.read_bytes()
                    )
                    self.assertEqual(run.returncode, 0, run.stderr)
                    result = tomllib.loads(target.read_text())
                    self.assertEqual(result[key], value)

    def test_errors_preserve_destination(self):
        """Keep the previous output when parsing or evaluation fails."""
        with TemporaryDirectory() as directory:
            target = Path(directory) / "settings.toml"
            target.write_text("value = 5\n")
            for source in (b"const bad = @", b"^(missing)", b"\xff"):
                with self.subTest(source=source):
                    run = self.execute(["-o", target], source)
                    self.assertEqual(run.returncode, 1)
                    self.assertIn("Ошибка", run.stderr.decode())
                    self.assertEqual(target.read_text(), "value = 5\n")
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_required_output(self):
        """Output path is a mandatory argument."""
        run = self.execute([], b"1")
        self.assertEqual(run.returncode, 2)
        self.assertIn(b"--output", run.stderr)

    def test_missing_parent(self):
        """Return a diagnostic when the output directory is absent."""
        with TemporaryDirectory() as directory:
            run = self.execute(
                ["-o", Path(directory) / "missing" / "target.toml"], b"1",
            )
            self.assertEqual(run.returncode, 1)
            self.assertIn("Ошибка", run.stderr.decode())
