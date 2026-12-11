import sys
from memory import is_valid_hex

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