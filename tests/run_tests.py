import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


TESTS_DIR = HERE / "tests" if (HERE / "tests").is_dir() else HERE
TIMEOUT = 30


def default_vole_path():
    for candidate in (HERE / "vole.py", HERE.parent / "vole.py"):
        if candidate.exists():
            return candidate
    return HERE / "vole.py"


def normalize(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def find_tests(selected):
    programs = sorted(
        p for p in TESTS_DIR.glob("*.txt") if not p.name.endswith(".expected.txt")
    )
    if selected:
        wanted = {name for name in selected}
        programs = [
            p for p in programs if p.stem in wanted or p.name in wanted
        ]
        missing = wanted - {p.stem for p in programs} - {p.name for p in programs}
        for name in sorted(missing):
            print(f"? {name}: test dosyası bulunamadı")
    return programs
