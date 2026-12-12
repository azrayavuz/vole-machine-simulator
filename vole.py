import sys
from float8 import format_value
from memory import get_changed_memory, is_valid_hex

MAX_STEPS = 1000


def read_cli_args(args):
    if not args:
        return None, False, 0, ["Usage: python vole.py program.txt [--trace] [--start XY]"]

    program_file = args[0]
    show_trace = False
    start_pc = 0
    errors = []

    i = 1
    while i < len(args):
        arg = args[i]
        if arg == "--trace":
            show_trace = True
            i += 1
        elif arg == "--start":
            if i + 1 >= len(args) or not is_valid_hex(args[i + 1], 2):
                errors.append("Invalid --start address")
                break
            start_pc = int(args[i + 1], 16)
            i += 2
        else:
            errors.append(f"Unknown argument: {arg}")
            i += 1

    return program_file, show_trace, start_pc, errors
    

def signed_byte(num):
    val = num & 0xFF
    if val >= 0x80:
        return val - 256
    return val


def f_mode_text(reg_val, mode):
    val = reg_val & 0xFF
    m = mode & 0xF
    if m == 0:
        return f"{val:02X}"
    if m == 1:
        return str(signed_byte(val))
    if m == 2:
        if 32 <= val <= 126:
            return chr(val)
        return f"\\x{val:02X}"
    if m == 3:
        return format_value(val)
    return f"{val:02X}"


def regs_line(regs):
    out = []
    for idx in range(len(regs)):
        out.append(f"R{idx:X}={regs[idx]:02X}")
    return " ".join(out)


def final_state_text(reason, pc, regs, init_mem, mem):
    lines = [
        "FINAL STATE:",
        f"STOP: {reason} at PC={pc:02X}",
        regs_line(regs),
        "CHANGED MEMORY:",
    ]
    changed = get_changed_memory(init_mem, mem)
    if len(changed) == 0:
        lines.append("None")
    else:
        for addr, val in changed:
            lines.append(f"{addr:02X}: {val:02X}")
    return "\n".join(lines) 