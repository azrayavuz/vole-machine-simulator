"""Vole machine memory module."""

MEMORY_SIZE = 256 # Vole makinesinde toplam 256 byte (00h - FFh) bellek var
HEX_CHARS = set("0123456789ABCDEFabcdef")
FALLBACK_ENCODING = "cp1254"

def create_memory():
    # Başlangıçta tüm bellek hücrelerini 0 olarak oluşturuyorum
    return [0] * MEMORY_SIZE 

def clean_line(line):
    # ';' işaretinden sonrasını yorum kabul edip atıyorum, baştaki/sondaki boşlukları temizliyorum
    without_comments = line.split(";")[0]
    return without_comments.strip()


def is_valid_hex(text, length):
    # Metnin istenen uzunlukta ve tamamen geçerli hex karakterlerden oluştuğunu kontrol eder
    return len(text) == length and all(ch in HEX_CHARS for ch in text)


def parse_program_lines(lines):
    entries = [] # Geçerli (adres, hex_değer) çiftlerini burada toplayacağım
    errors = [] # Hatalı satır mesajlarını biriktireceğim liste

    for line_no, raw_line in enumerate(lines, start=1):
        cleaned = clean_line(raw_line)
        if not cleaned:
            # Boş satırları veya tamamen yorum olan satırları atla
            continue

        if cleaned.count(":") != 1:
            # Her satırda tam bir tane ':' ayracı olmalı
            if ":" not in cleaned:
                errors.append(f"Line {line_no}: missing ':' in '{cleaned}'")
            else:
                errors.append(f"Line {line_no}: too many ':' in '{cleaned}'")
            continue

        addr_part, val_part = [p.strip() for p in cleaned.split(":")]

        if not is_valid_hex(addr_part, 2) or not (
            is_valid_hex(val_part, 2) or is_valid_hex(val_part, 4)
        ):
            # Adres 2 haneli, değer ise 2 veya 4 haneli geçerli hex olmalı
            errors.append(f"Line {line_no}: invalid hex value '{cleaned}'")
            continue

        addr = int(addr_part, 16)
        byte_count = len(val_part) // 2

        if addr + byte_count > MEMORY_SIZE:
            # Yazılan byte'lar FF sınırını taşarsa hata ver
            errors.append(f"Line {line_no}: value at '{addr_part.upper()}' does not fit in memory")
            continue

        entries.append((addr, val_part.upper()))

    return entries, errors 


def read_lines(filepath):
    with open(filepath, "rb") as file:
        raw = file.read()
    for encoding in ("utf-8-sig", FALLBACK_ENCODING):
        try:
            return raw.decode(encoding).splitlines()
        except UnicodeDecodeError:
            continue
    return None

    
def load_program_from_file(filepath):
    memory = create_memory()
    try:
        lines = read_lines(filepath)
    except OSError as exc:
        # Dosya okunamazsa boş bellek ve hata mesajı döndür
        return memory, memory.copy(), [f"cannot read '{filepath}': {exc.strerror or exc}"]

    if lines is None:
        return memory, memory.copy(), [f"'{filepath}' is not a text file"]

    entries, errors = parse_program_lines(lines)
    if errors:
        # Satırlarda hata varsa yarım yamalak yükleme yapmadan temiz bellek döndür
        return create_memory(), create_memory(), errors

    for addr, val_hex in entries:
        # Hex metni ikişer karakter (1 byte) ayırıp sırayla belleğe yazıyorum
        for i in range(0, len(val_hex), 2):
            byte_val = int(val_hex[i : i + 2], 16)
            memory[addr + (i // 2)] = byte_val
    # Hem başlangıç halini karşılaştırmak için kopyasını hem de güncel belleği döndür
    return memory, memory.copy(), [] 

def read_byte(memory, addr):
    # Adresi 8 bit (0xFF) ile maskeleyerek taşma olmadan okur
    return memory[addr & 0xFF]


def write_byte(memory, addr, value):
    # Hem adresi hem de değeri 8 bit sınırında tutarak belleğe yazar
    memory[addr & 0xFF] = value & 0xFF


def read_instruction(memory, pc):
    # Komutlar 16 bit: ilk byte yüksek (high), sonraki byte düşük (low) kısım
    high = memory[pc & 0xFF]
    low = memory[(pc + 1) & 0xFF]
    return (high << 8) | low


def get_changed_memory(initial_memory, current_memory):
    # Çalışma sonunda başlangıca göre değeri değişen bellek hücrelerini bulur
    changed = []
    for addr in range(MEMORY_SIZE):
        if current_memory[addr] != initial_memory[addr]:
            changed.append((addr, current_memory[addr]))
    return changed