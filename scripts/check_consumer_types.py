"""Check public overloads and model constraints in consumer code."""

from pathlib import Path
from re import findall
from subprocess import run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "typing"
CHECKERS = (
    ("pyright",),
    ("mypy", "--no-error-summary"),
    (
        "pyrefly",
        "check",
        "--config",
        str(ROOT / "pyproject.toml"),
        "--output-format",
        "min-text",
    ),
    ("ty", "check", "--output-format", "concise"),
)


def check(command: tuple[str, ...], target: Path) -> tuple[int, str]:
    result = run(
        (*command, str(target)), cwd=ROOT, capture_output=True, text=True, timeout=40
    )
    return result.returncode, result.stdout + result.stderr


def main() -> None:
    source = (FIXTURES / "invalid.py.txt").read_text(encoding="utf-8")
    expected = {
        number
        for number, line in enumerate(source.splitlines(), 1)
        if line.endswith("# rejected")
    }
    with TemporaryDirectory(prefix="cwa-consumer-") as directory:
        invalid = Path(directory) / "invalid.py"
        invalid.write_text(source, encoding="utf-8")
        for command in CHECKERS:
            status, output = check(command, FIXTURES / "valid.py")
            if status:
                raise SystemExit(f"{command[0]} rejected valid SDK usage:\n{output}")
            status, output = check(command, invalid)
            lines = {int(line) for line in findall(r"invalid\.py:(\d+):", output)}
            if status != 1 or lines != expected:
                raise SystemExit(
                    f"{command[0]} expected diagnostics on {sorted(expected)}:\n{output}"
                )


if __name__ == "__main__":
    main()
