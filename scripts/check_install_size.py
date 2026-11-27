"""Measure the installed size of the wheel with each extra in clean targets."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRAS = ("base", "polars", "pandas", "arrow", "fast", "geo", "all")
MIB = 1024**2


def installed_size(
    wheel: Path, extra: str, target: Path, args: argparse.Namespace
) -> int:
    name = "cwa" if extra == "base" else f"cwa[{extra}]"
    command = [
        "uv",
        "pip",
        "install",
        "--quiet",
        "--target",
        str(target),
        "--python-version",
        args.python,
        "--only-binary",
        ":all:",
        f"{name} @ {wheel.as_uri()}",
    ]
    if args.platform:
        command += ["--python-platform", args.platform]
    if args.compile_bytecode:
        command.append("--compile-bytecode")
    subprocess.run(command, check=True)
    return sum(path.stat().st_size for path in target.rglob("*") if path.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extras", nargs="*", choices=EXTRAS, default=EXTRAS)
    parser.add_argument("--python", default="3.13")
    parser.add_argument("--platform", help="a uv --python-platform target")
    parser.add_argument("--compile-bytecode", action="store_true")
    parser.add_argument("--max-base-mib", type=float)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        temporary = Path(directory)
        subprocess.run(
            ["uv", "build", "--quiet", "--wheel", "--out-dir", str(temporary)],
            cwd=ROOT,
            check=True,
        )
        (wheel,) = temporary.glob("*.whl")
        sizes = {
            extra: installed_size(wheel, extra, temporary / extra, args) / MIB
            for extra in args.extras
        }
    for extra, size in sizes.items():
        print(f"{extra:<8}{size:8.1f} MiB")
    base = sizes.get("base")
    if args.max_base_mib is not None and base is not None and base > args.max_base_mib:
        print(f"The base install exceeds {args.max_base_mib} MiB.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
