import sys
from cpu import CPU, disassemble
from memory import ( 
    get_changed_memory, 
    is_valid_hex,
    load_program_from_file,
)

INSTRUCTION_COLUMN = 27
TRACE_HEADER = (
    f"{'STEP':>6} {'PC':>2} {'IR':<4} "
    f"{'INSTRUCTION':<{INSTRUCTION_COLUMN}}EFFECT"
)


def read_cli_args(args):
    # Komut satırından gelen program dosyası, --trace ve --start parametrelerini ayrıştırıyorum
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
            # Başlangıç adresi mutlaka 2 haneli geçerli hex olmalı
            if i + 1 >= len(args) or not is_valid_hex(args[i + 1], 2):
                errors.append("Invalid --start address")
                break
            start_pc = int(args[i + 1], 16)
            i += 2
        else:
            errors.append(f"Unknown argument: {arg}")
            i += 1

    return program_file, show_trace, start_pc, errors


def regs_lines(regs):
    # R0-RF register'larını 8'erli iki satır halinde hex olarak biçimlendiriyorum
    lines = []
    for start in range(0, len(regs), 8):
        part = [f"R{i:X}={regs[i]:02X}" for i in range(start, start + 8)]
        lines.append("  " + " ".join(part))
    return lines


def changed_memory_text(init_mem, mem):
    # Başlangıca göre değişen bellek hücrelerini tek satırda özetliyorum
    changed = get_changed_memory(init_mem, mem)
    if not changed:
        return "  Changed memory: none"
    text = ", ".join(f"[{addr:02X}]={val:02X}" for addr, val in changed)
    return f"  Changed memory: {text}"


def final_state_text(reason, pc, regs, init_mem, mem, steps):
    # Simülasyon bitimindeki durma sebebini, PC, adım sayısını, register'ları ve değişen belleği yazdırıyorum
    lines = ["FINAL STATE:"]
    lines.append(f"  {reason} at PC={pc:02X} after {steps} steps")
    lines.extend(regs_lines(regs))
    lines.append(changed_memory_text(init_mem, mem))
    return "\n".join(lines) 


def trace_line(step, pc, ir, effect):
    # Tek bir yürütme adımını tablo hizasında biçimlendiriyorum
    text = f"{step:>6} {pc:02X} {ir:04X} {disassemble(ir):<{INSTRUCTION_COLUMN}}{effect}"
    return text.rstrip()


def print_load_errors(errors):
    # Dosya yükleme hatalarını satır numaraları ve toplam hata sayısıyla yazdırıyorum
    print("LOAD ERRORS:")
    for err in errors:
        print(f"  {err}")
    print(f"  {len(errors)} error(s) found. Program not run.")


def main(argv=None):
    # Ana akış: argümanları oku, programı belleğe yükle, simüle et ve sonuçları yazdır
    if argv is None:
        argv = sys.argv[1:]

    program_file, show_trace, start_pc, arg_errors = read_cli_args(argv)
    if arg_errors:
        for err in arg_errors:
            print(err)
        return 2

    mem, init_mem, load_errors = load_program_from_file(program_file)
    if load_errors:
        print_load_errors(load_errors)
        return 1

    cpu = CPU(mem, start_pc)
    rows, stop_reason = cpu.run()

    print("OUTPUT:")
    if not cpu.output:
        print("  none")
    for item in cpu.output:
        print(f"  {item}")

    if show_trace:
        print("TRACE:")
        print(TRACE_HEADER)
        for number, pc, ir, effect in rows:
            print(trace_line(number, pc, ir, effect))

    print(final_state_text(stop_reason, cpu.pc, cpu.reg, init_mem, mem, len(rows)))
    return 0


if __name__ == "__main__":   
    sys.exit(main())