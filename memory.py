"""Vole machine memory module."""

MEMORY_SIZE = 256
HEX_CHARS = set("0123456789ABCDEFabcdef")

def create_memory():
    return [0] * MEMORY_SIZE 

def clean_line(line):
    without_comments = line.split(";")[0]
    return without_comments.strip()


def is_valid_hex(text, length):
    return len(text) == length and all(ch in HEX_CHARS for ch in text)


def parse_program_lines(lines):
    entries = []
    errors = []

    for line_no, raw_line in enumerate(lines, start=1):
        cleaned = clean_line(raw_line)
        if not cleaned:
            continue

        if cleaned.count(":") != 1:
            errors.append(f"Line {line_no}: invalid syntax '{cleaned}'")
            continue

        addr_part, val_part = [p.strip() for p in cleaned.split(":")]

        if not is_valid_hex(addr_part, 2):
            errors.append(f"Line {line_no}: invalid address '{addr_part}'")
            continue

        if not (is_valid_hex(val_part, 2) or is_valid_hex(val_part, 4)):
            errors.append(f"Line {line_no}: invalid value '{val_part}'")
            continue

        addr = int(addr_part, 16)
        byte_count = len(val_part) // 2

        if addr + byte_count > MEMORY_SIZE:
            errors.append(f"Line {line_no}: entry at {addr_part.upper()} exceeds memory FF")
            continue

        entries.append((addr, val_part.upper()))

    return entries, errors 
    
def load_program_from_file(filepath):
    memory = create_memory()
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            lines = file.readlines()
    except OSError as exc:
        return memory, memory.copy(), [f"File error: {exc}"]

    entries, errors = parse_program_lines(lines)
    if errors:
        return create_memory(), create_memory(), errors

    for addr, val_hex in entries:
        for i in range(0, len(val_hex), 2):
            byte_val = int(val_hex[i : i + 2], 16)
            memory[addr + (i // 2)] = byte_val

    return memory, memory.copy(), [] 

def read_byte(memory, addr):
    return memory[addr & 0xFF]


def write_byte(memory, addr, value):
    memory[addr & 0xFF] = value & 0xFF


def read_instruction(memory, pc):
    high = memory[pc & 0xFF]
    low = memory[(pc + 1) & 0xFF]
    return (high << 8) | low


def get_changed_memory(initial_memory, current_memory):
    changed = []
    for addr in range(MEMORY_SIZE):
        if current_memory[addr] != initial_memory[addr]:
            changed.append((addr, current_memory[addr]))
    return changed