import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent # Bu betiğin bulunduğu klasörün tam yolu


# Test dosyalarının aranacağı klasör: yanında "tests/" varsa orası, yoksa betiğin kendi klasörü
TESTS_DIR = HERE / "tests" if (HERE / "tests").is_dir() else HERE
TIMEOUT = 30


def default_vole_path():
    # varsayılan vole.py yolunu bulmaya çalışır
    # önce betiğin yanına, sonra bir üst klasöre bakar
    for candidate in (HERE / "vole.py", HERE.parent / "vole.py"):
        if candidate.exists():
            return candidate
    return HERE / "vole.py"


def normalize(text):
    # Çıktı karşılaştırmasını yapmak için metni standartlaştırır
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def find_tests(selected):
     # tests klasöründeki .txt test programlarını bulur."expected.txt"çıktı dosyaları,test değil.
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
    # Tek bir test programını çalıştırır ve sonucu döndürür:
    # "PASS" (geçti), "FAIL" (kaldı) veya "EKSIK" (beklenen çıktı yok)
    expected_path = program.with_name(program.stem + ".expected.txt")

    if not expected_path.exists() or not expected_path.read_text(encoding="utf-8").strip():
        return "EKSIK", ["beklenen çıktı yok — elle hesaplayıp .expected.txt olarak yaz"]

    # Simülatör komutu: python vole.py <test_dosyası> [--trace]
    cmd = [sys.executable, str(vole_path), str(program)]
    if trace:
        cmd.append("--trace")

    try:
        # Simülatörü ayrı süreçte çalıştır; stdout/stderr'i topla, en fazla TIMEOUT sn bekle
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=TIMEOUT
        )
    except subprocess.TimeoutExpired:
        return "FAIL", [f"simülatör {TIMEOUT} sn içinde bitmedi"]
    except OSError as exc:
        return "FAIL", [f"simülatör çalıştırılamadı: {exc}"]

    # Simülatör sıfırdan farklı çıkış kodu (hata) verdiyse başarısız say
    if result.returncode != 0:
        detail = [f"çıkış kodu {result.returncode}"]
        if result.stderr.strip():
            detail += ["stderr:", *result.stderr.strip().split("\n")[:10]]
        return "FAIL", detail

    got = normalize(result.stdout)
    want = normalize(expected_path.read_text(encoding="utf-8"))

    if got == want:
        return "PASS", []

    # Eşit değilse ilk farklı satırı bul ve raporla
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


def main():
     # Komut satırı arayüzünü kurar
    parser = argparse.ArgumentParser(description="Vole simülatörü test çalıştırıcısı")
    parser.add_argument("tests", nargs="*", help="sadece bu test(ler)i çalıştır")
    parser.add_argument("--trace", action="store_true", help="--trace ile çalıştır")
    parser.add_argument(
        "--vole",
        default=str(default_vole_path()),
        help="vole.py yolu (varsayılan: betiğin yanı veya bir üst klasör)",
    )
    args = parser.parse_args()

    # vole.py gerçekten var mı kontrol et
    vole_path = Path(args.vole)
    if not vole_path.exists():
        print(f"vole.py bulunamadı: {vole_path}")
        print("--vole ../workspace/python/vole-machine-simulator/vole.py ile yol ver.")
        return 2

    # Çalıştırılacak testleri bul
    programs = find_tests(args.tests)
    if not programs:
        print("tests/ içinde test programı yok.")
        return 2

    # Sonuç sayaçları
    counts = {"PASS": 0, "FAIL": 0, "EKSIK": 0}
    for program in programs:
        status, detail = run_one(program, vole_path, args.trace)
        counts[status] += 1
        print(f"{status:5}  {program.name}")
        for line in detail:
            print(f"       {line}")

    total = len(programs)
    print()
    print(
        f"{counts['PASS']}/{total} geçti"
        f"  ·  {counts['FAIL']} kaldı  ·  {counts['EKSIK']} beklenen çıktı eksik"
    )
    return 1 if counts["FAIL"] else 0 # en az bir FAIL varsa 1, yoksa 0 döndür

# Bu dosya doğrudan çalıştırıldığında main()'i çağır ve çıkış kodunu OS'e ilet
if __name__ == "__main__":
    sys.exit(main())
