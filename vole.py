import sys
from cpu import CPU
from float8 import FloatOverflowError, add as float8_add, format_value
from memory import ( 
    get_changed_memory, 
    is_valid_hex,
    load_program_from_file,
    read_byte,
    write_byte,
)
MAX_STEPS = 1000  # Sonsuz döngüyü önlemek için maksimum adım sınırı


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


def signed_byte(num):
    # 8 bitlik değeri ikiye tümleyen (signed) tam sayıya çeviriyorum
    val = num & 0xFF
    if val >= 0x80:
        return val - 256
    return val


def f_mode_text(reg_val, mode):
    # F (OUT) komutunun alt moduna göre register değerini biçimlendiriyorum
    val = reg_val & 0xFF
    m = mode & 0xF
    if m == 0:
        # Mod 0: 2 haneli hex
        return f"{val:02X}"
    if m == 1:
        # Mod 1: işaretli (signed) ondalık sayı
        return str(signed_byte(val))
    if m == 2:
        # Mod 2: yazdırılabilir ASCII karakter, değilse kaçış kodu
        if 32 <= val <= 126:
            return chr(val)
        return f"\\x{val:02X}"
    if m == 3:
        # Mod 3: float8 formatı
        return format_value(val)
    return f"{val:02X}"


def regs_line(regs):
    # Tüm R0-RF register'larını tek satırda hex olarak birleştiriyorum
    out = []
    for idx in range(len(regs)):
        out.append(f"R{idx:X}={regs[idx]:02X}")
    return " ".join(out)


def final_state_text(reason, pc, regs, init_mem, mem):
    # Simülasyon bitimindeki durma sebebini, PC, register'ları ve değişen belleği yazdırıyorum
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

def disasm(ir):
    # 16 bitlik komutu (IR) okunabilir assembly benzeri metne çeviriyorum
    op = (ir >> 12) & 0xF
    r = (ir >> 8) & 0xF
    s = (ir >> 4) & 0xF
    t = ir & 0xF
    xy = ir & 0xFF

    if op == 1:
        return f"LOAD R{r:X}, [{xy:02X}]"
    if op == 2:
        return f"LOAD R{r:X}, {xy:02X}"
    if op == 3:
        return f"STORE [{xy:02X}], R{r:X}"
    if op == 4:
        return f"MOVE R{t:X}, R{s:X}"
    if op == 5:
        return f"ADD R{r:X}, R{s:X}, R{t:X}"
    if op == 6:
        return f"FADD R{r:X}, R{s:X}, R{t:X}"
    if op == 7:
        return f"OR R{r:X}, R{s:X}, R{t:X}"
    if op == 8:
        return f"AND R{r:X}, R{s:X}, R{t:X}"
    if op == 9:
        return f"XOR R{r:X}, R{s:X}, R{t:X}"
    if op == 0xA:
        return f"ROR R{r:X}, {t:X}"
    if op == 0xB:
        return f"JMP R{r:X}==R0 -> {xy:02X}"
    if op == 0xC:
        return "HALT"
    if op == 0xD:
        return f"LOAD R{r:X}, [R{s:X}]"
    if op == 0xE:
        return f"STORE [R{s:X}], R{r:X}"
    if op == 0xF:
        return f"OUT R{r:X}, {t:X}"
    return f"INVALID {ir:04X}"


def run_step(cpu, out_list):
    # Bellekteki 2 byte'lık komutu alıp çalıştırıyor ve adım özetini döndürüyorum
    pc_before = cpu.pc & 0xFF
    b1 = read_byte(cpu.memory, pc_before)
    b2 = read_byte(cpu.memory, (pc_before + 1) & 0xFF)
    ir = (b1 << 8) | b2
    cpu.ir = ir
    cpu.pc = (pc_before + 2) & 0xFF

    op = (ir >> 12) & 0xF
    r = (ir >> 8) & 0xF
    s = (ir >> 4) & 0xF
    t = ir & 0xF
    xy = ir & 0xFF

    try:
        if op == 1:
            val = read_byte(cpu.memory, xy)
            cpu.reg[r] = val
            return pc_before, ir, f"R{r:X}={val:02X}", None
        if op == 2:
            cpu.reg[r] = xy
            return pc_before, ir, f"R{r:X}={xy:02X}", None
        if op == 3:
            val = cpu.reg[r] & 0xFF
            write_byte(cpu.memory, xy, val)
            return pc_before, ir, f"MEM[{xy:02X}]={val:02X}", None
        if op == 6:
            # Float8 toplama işlemi
            res = float8_add(cpu.reg[s] & 0xFF, cpu.reg[t] & 0xFF) & 0xFF
            cpu.reg[r] = res
            return pc_before, ir, f"R{r:X}={res:02X}", None
        if op == 0xD:
            addr = cpu.reg[s] & 0xFF
            val = read_byte(cpu.memory, addr)
            cpu.reg[r] = val
            return pc_before, ir, f"R{r:X}={val:02X}", None
        if op == 0xE:
            addr = cpu.reg[s] & 0xFF
            val = cpu.reg[r] & 0xFF
            write_byte(cpu.memory, addr, val)
            return pc_before, ir, f"MEM[{addr:02X}]={val:02X}", None
        if op == 0xF:
            # Çıktı komutunda üretilen metni çıkış listesine ekliyorum
            txt = f_mode_text(cpu.reg[r], t)
            out_list.append(txt)
            return pc_before, ir, f"OUT={txt}", None
        if op in (4, 5, 7, 8, 9, 0xA, 0xB, 0xC):
            # CPU sınıfının kendi adım mantığını kullanacak komutlar için PC'yi eski haline alıyorum
            cpu.pc = pc_before
            old = list(cpu.reg)
            cpu.step()
            cpu.pc &= 0xFF
            if cpu.halted:
                return pc_before, ir, "HALT", "HALT"
            changed = []
            for i in range(len(cpu.reg)):
                if cpu.reg[i] != old[i]:
                    changed.append(f"R{i:X}={cpu.reg[i]:02X}")
            note = ", ".join(changed) if changed else f"PC={cpu.pc:02X}"
            return pc_before, ir, note, None

        cpu.pc = pc_before
        return pc_before, ir, f"INVALID {op:X}", "INVALID INSTRUCTION"
    except FloatOverflowError:
        cpu.pc = pc_before
        return pc_before, ir, "FLOAT OVERFLOW", "FLOAT OVERFLOW"


def simulate(mem, start_pc):
    # Programı adım adım çalıştırıp trace, çıktı ve bitiş durumunu topluyorum
    cpu = CPU(mem)
    cpu.pc = start_pc & 0xFF
    out_list = []
    trace_lines = []
    stop_reason = None

    for step in range(1, MAX_STEPS + 1):
        pc_now, ir, info, stop = run_step(cpu, out_list)
        trace_lines.append(f"#{step} PC={pc_now:02X} IR={ir:04X} {disasm(ir)} | {info}")
        if stop is not None:
            stop_reason = stop
            break

    if stop_reason is None:
        stop_reason = "STEP LIMIT REACHED"

    return out_list, trace_lines, stop_reason, cpu.pc, cpu.reg

def main(argv=None):
    # Ana akış: argümanları oku, programı belleğe yükle, simüle et ve sonuçları yazdır
    if argv is None:
        argv = sys.argv[1:]

    program_file, show_trace, start_pc, arg_errors = read_cli_args(argv)
    if arg_errors:
        for err in arg_errors:
            print(err)
        return

    mem, init_mem, load_errors = load_program_from_file(program_file)
    if load_errors:
        for err in load_errors:
            print(err)
        return

    out_list, trace_lines, stop_reason, end_pc, regs = simulate(mem, start_pc)

    print("OUTPUT:")
    if len(out_list) == 0:
        print("None")
    else:
        for item in out_list:
            print(item)

    if show_trace:
        print("TRACE:")
        for line in trace_lines:
            print(line)

    print(final_state_text(stop_reason, end_pc, regs, init_mem, mem))


if __name__ == "__main__":
    main()