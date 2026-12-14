"""Vole CPU core module."""
from float8 import FloatOverflowError, add as float8_add, format_value
from memory import read_byte, write_byte

REGISTER_COUNT = 16  # Vole mimarisinde toplam 16 adet (R0-RF) register bulunur
MAX_STEPS = 1000
OUTPUT_MODE_NAMES = {0: "hex", 1: "signed", 2: "char", 3: "float"}


def signed_byte(value):
    value &= 0xFF
    return value - 256 if value >= 0x80 else value


def format_output(value, mode):
    value &= 0xFF
    mode &= 0xF
    if mode == 1:
        return str(signed_byte(value))
    if mode == 2:
        return chr(value) if 32 <= value <= 126 else f"\\x{value:02X}"
    if mode == 3:
        return format_value(value)
    return f"{value:02X}"


def create_registers():
    # Başlangıçta tüm register değerlerini 0 olarak oluşturur
    return [0] * REGISTER_COUNT


def disassemble(ir):
    # 16-bit komutu (IR) alanlarına ayırıp okunabilir assembly metnine çevirir
    opcode = (ir >> 12) & 0xF
    R = (ir >> 8) & 0xF
    S = (ir >> 4) & 0xF
    T = ir & 0xF
    xy = ir & 0xFF

    if opcode == 1:
        return f"LOAD R{R:X} <- [{xy:02X}]"
    if opcode == 2:
        return f"LOAD R{R:X} <- {xy:02X}"
    if opcode == 3:
        return f"STORE [{xy:02X}] <- R{R:X}"
    if opcode == 4:
        return f"MOVE R{T:X} <- R{S:X}"
    if opcode == 5:
        return f"ADD R{R:X} <- R{S:X} + R{T:X}"
    if opcode == 6:
        return f"FADD R{R:X} <- R{S:X} + R{T:X}"
    if opcode == 7:
        return f"OR R{R:X} <- R{S:X} | R{T:X}"
    if opcode == 8:
        return f"AND R{R:X} <- R{S:X} & R{T:X}"
    if opcode == 9:
        return f"XOR R{R:X} <- R{S:X} ^ R{T:X}"
    if opcode == 0xA:
        return f"ROR R{R:X} <- {T:X}"
    if opcode == 0xB:
        return f"JUMP {xy:02X} if R{R:X} == R0"
    if opcode == 0xC:
        return "HALT"
    if opcode == 0xD:
        return f"LOAD R{R:X} <- [R{T:X}]"
    if opcode == 0xE:
        return f"STORE [R{T:X}] <- R{R:X}"
    if opcode == 0xF:
        return f"OUT R{R:X} as {OUTPUT_MODE_NAMES.get(T, 'hex')}"
    return "INVALID"


class CPU:
    def __init__(self, memory, start_pc=0):
        # CPU bileşenlerini (register'lar, PC, IR, bellek ve durum bayrakları) başlatır
        self.reg = create_registers()
        self.pc = start_pc & 0xFF
        self.ir = 0
        self.memory = memory
        self.halted = False
        self.stop_reason = None
        self.steps = 0
        self.output = []
        self.trace = []

    def step(self):
        # CPU durmuşsa yeni adım çalıştırma
        if self.halted:
            return self.pc, self.ir, "", self.stop_reason

        # Fetch (Getirme): Bellekteki 2 byte'lık komutu okur ve PC'yi sonraki komuta ilerletir
        pc_before = self.pc & 0xFF
        next_addr = (pc_before + 1) & 0xFF
        self.ir = (self.memory[pc_before] << 8) | self.memory[next_addr]
        self.pc = (pc_before + 2) & 0xFF

        # Decode (Çözme): Komutun opcode ve register alanlarını ayırır
        opcode = (self.ir >> 12) & 0xF
        R = (self.ir >> 8) & 0xF
        S = (self.ir >> 4) & 0xF
        T = self.ir & 0xF
        xy = self.ir & 0xFF

        # Execute (Çalıştırma): Opcode'a göre ilgili işlemi yapar
        before = list(self.reg)
        overflow = False
        effect = None

        if opcode == 1:
            # LOAD: xy bellek adresindeki değeri R register'ına yükler
            self.reg[R] = read_byte(self.memory, xy)
            effect = f"R{R:X}={self.reg[R]:02X}"
        elif opcode == 2:
            # LOAD: R register'ına doğrudan xy sabit değerini yükler
            self.reg[R] = xy
            effect = f"R{R:X}={xy:02X}"
        elif opcode == 3:
            # STORE: R register'ındaki değeri xy bellek adresine yazar
            write_byte(self.memory, xy, self.reg[R])
            effect = f"[{xy:02X}]={self.reg[R]:02X}"
        elif opcode == 4:
            # MOVE: S register'ındaki değeri T register'ına kopyalar
            self.reg[T] = self.reg[S] & 0xFF
        elif opcode == 5:
            # ADD: S ve T register'larını 8-bit ikiye tümleyen olarak toplar, sonucu R'ye yazar
            a = self.reg[S] & 0xFF
            b = self.reg[T] & 0xFF
            result = (a + b) & 0xFF
            self.reg[R] = result
            # İki değer aynı işaretliyken sonuç farklı işaretli çıkarsa taşma (overflow) olur
            overflow = ((a >> 7) & 1) == ((b >> 7) & 1) and ((result >> 7) & 1) != ((a >> 7) & 1)
        elif opcode == 6:
            # FADD: S ve T register'larını 8-bit kayan noktalı sayı olarak toplar
            try:
                self.reg[R] = float8_add(self.reg[S], self.reg[T]) & 0xFF
                effect = f"R{R:X}={self.reg[R]:02X}"
            except FloatOverflowError:
                self.pc = pc_before
                self.halted = True
                self.stop_reason = "FLOAT OVERFLOW"
                effect = ""
        elif opcode == 7:
            # OR: S ve T üzerinde bit düzeyinde VEYA işlemi yapar
            self.reg[R] = (self.reg[S] | self.reg[T]) & 0xFF
        elif opcode == 8:
            # AND: S ve T üzerinde bit düzeyinde VE işlemi yapar
            self.reg[R] = (self.reg[S] & self.reg[T]) & 0xFF
        elif opcode == 9:
            # XOR: S ve T üzerinde bit düzeyinde özel VEYA işlemi yapar
            self.reg[R] = (self.reg[S] ^ self.reg[T]) & 0xFF
        elif opcode == 0xA:
            # ROR: R değerini sağa doğru T bit dairesel olarak kaydırır
            count = self.ir & 0xF
            value = self.reg[R] & 0xFF
            for _ in range(count):
                lsb = value & 1
                value = ((value >> 1) | (lsb << 7)) & 0xFF
            self.reg[R] = value
        elif opcode == 0xB:
            # JMPEQ: R değeri R0'a eşitse PC'yi xy adresine atlatır
            if (self.reg[0] & 0xFF) == (self.reg[R] & 0xFF):
                self.pc = xy
            effect = f"PC={self.pc:02X}"
        elif opcode == 0xC:
            # HALT: PC'yi durma adresinde sabitler ve CPU'yu durdurur
            self.pc = pc_before
            self.halted = True
            self.stop_reason = "HALT"
            effect = ""
        elif opcode == 0xD:
            # LOAD (dolaylı): T register'ındaki adresten okunan değeri R'ye yükler
            self.reg[R] = read_byte(self.memory, self.reg[T])
            effect = f"R{R:X}={self.reg[R]:02X}"
        elif opcode == 0xE:
            # STORE (dolaylı): R register'ındaki değeri T register'ındaki adrese yazar
            addr = self.reg[T]
            write_byte(self.memory, addr, self.reg[R])
            effect = f"[{addr:02X}]={self.reg[R]:02X}"
        elif opcode == 0xF:
            # OUTPUT: R register'ındaki değeri T moduna göre çıktı listesine ekler
            text = format_output(self.reg[R], T)
            self.output.append(text)
            effect = f"output: {text}"
        else:
            # Tanımsız komut gelirse hatayı kaydedip CPU'yu durdurur
            self.pc = pc_before
            self.halted = True
            self.stop_reason = "INVALID INSTRUCTION"
            effect = ""

        if effect is None:
            effect = ", ".join(
                f"R{i:X}={val:02X}"
                for i, val in enumerate(self.reg)
                if val != before[i]
            )
        if overflow:
            effect = f"{effect} OVERFLOW".strip()

        # Çalıştırılan adımın bilgisini trace geçmişine ekler
        ovf_text = " OVERFLOW" if overflow else ""
        self.trace.append(
            f"PC={pc_before:02X} IR={self.ir:04X} | {disassemble(self.ir)} | next_PC={self.pc:02X}{ovf_text}"
        )

        # Sonsuz döngüleri önlemek için adım sayısını kontrol eder
        self.steps += 1
        if self.steps >= MAX_STEPS and not self.halted:
            self.halted = True
            self.stop_reason = "STEP LIMIT REACHED"

        return pc_before, self.ir, effect, self.stop_reason

    def run(self, max_steps=MAX_STEPS):
        # Program durana veya adım sınırına ulaşana kadar adımları çalıştırır
        rows = []
        while not self.halted and self.steps < max_steps:
            pc, ir, effect, stop = self.step()
            rows.append((self.steps, pc, ir, effect))
            if stop is not None:
                return rows, stop
        return rows, self.stop_reason or "STEP LIMIT REACHED"


if __name__ == "__main__":
    # 1. PROGRAM: Döngü ve atlama (JMPEQ)
    # R0 = 0x00, R1 = 0x00 -> R1 == R0 olduğu için PC=0x06'yı atlayıp PC=0x08'deki HALT'a gider
    mem1 = [0] * 256
    prog1 = [
        0x20, 0x00,  # PC=00: R0 = 0x00
        0x21, 0x00,  # PC=02: R1 = 0x00
        0xB1, 0x08,  # PC=04: R1 == R0 ise PC = 0x08'e atla
        0x22, 0xFF,  # PC=06: (atlanırsa buraya gelir) R2 = 0xFF
        0xC0, 0x00,  # PC=08: HALT
    ]
    for i, b in enumerate(prog1):
        mem1[i] = b

    cpu1 = CPU(mem1)
    while not cpu1.halted:
        cpu1.step()

    print("--- PROGRAM 1 (Atlama / JMPEQ) ---")
    for line in cpu1.trace:
        print(line)
    print("R2 (atlanmışsa 0 olmalı):", cpu1.reg[2], "| Durma:", cpu1.stop_reason)

    # 2. PROGRAM: İkiye tümleyen toplama ve taşma (opcode == 5)
    # R1 = 0x7F (+127), R2 = 0x01 (+1), R3 = R1 + R2 -> OVERFLOW
    mem2 = [0] * 256
    prog2 = [
        0x21, 0x7F,  # PC=00: R1 = 0x7F
        0x22, 0x01,  # PC=02: R2 = 0x01
        0x53, 0x12,  # PC=04: R3 = R1 + R2
        0xC0, 0x00,  # PC=06: HALT
    ]
    for i, b in enumerate(prog2):
        mem2[i] = b

    cpu2 = CPU(mem2)
    while not cpu2.halted:
        cpu2.step()

    print("\n--- PROGRAM 2 (İkiye Tümleyen Toplama) ---")
    for line in cpu2.trace:
        print(line)
    print("R3:", hex(cpu2.reg[3]), "| Durma:", cpu2.stop_reason)