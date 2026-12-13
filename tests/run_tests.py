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


def run_one(program, vole_path, trace):
    expected_path = program.with_name(program.stem + ".expected.txt")

    if not expected_path.exists() or not expected_path.read_text(encoding="utf-8").strip():
        return "EKSIK", ["beklenen çıktı yok — hesaplar/SABLON.md ile elle hesapla"]

    cmd = [sys.executable, str(vole_path), str(program)]
    if trace:
        cmd.append("--trace")

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=TIMEOUT
        )
    except subprocess.TimeoutExpired:
        return "FAIL", [f"simülatör {TIMEOUT} sn içinde bitmedi"]
    except OSError as exc:
        return "FAIL", [f"simülatör çalıştırılamadı: {exc}"]

    if result.returncode != 0:
        detail = [f"çıkış kodu {result.returncode}"]
        if result.stderr.strip():
            detail += ["stderr:", *result.stderr.strip().split("\n")[:10]]
        return "FAIL", detail

    got = normalize(result.stdout)
    want = normalize(expected_path.read_text(encoding="utf-8"))

    if got == want:
        return "PASS", []

    detail = []
    for i in range(max(len(got), len(want))):
        g = got[i] if i < len(got) else "<satır yok>"
        w = want[i] if i < len(want) else "<satır yok>"
        if g != w:
            detail.append(f"ilk fark: satır {i + 1}")
            detail.append(f"  beklenen: {w}")
            detail.append(f"  gelen  : {g}")
            break
    detail.append(f"({len(want)} satır bekleniyordu, {len(got)} satır geldi)")
    return "FAIL", detail

