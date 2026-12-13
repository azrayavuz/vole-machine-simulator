"""Vole CPU core module."""

REGISTER_COUNT = 16


def create_registers():
    return [0] * REGISTER_COUNT
def disassemble(ir):
    opcode = (ir >> 12) & 0xF
    R = (ir >> 8) & 0xF
    S = (ir >> 4) & 0xF
    T = ir & 0xF
    xy = ir & 0xFF

    if opcode == 2:
        return f"LOAD R{R:X} = 0x{xy:02X}"
    if opcode == 4:
        return f"MOVE R{S:X} , R{T:X}"
    if opcode == 5:
        return f"ADD R{R:X} , R{S:X} , R{T:X}"
    if opcode == 7:
        return f"OR R{R:X} , R{S:X} , R{T:X}"
    if opcode == 8:
        return f"AND R{R:X} , R{S:X} , R{T:X}"
    if opcode == 9:
        return f"XOR R{R:X} , R{S:X} , R{T:X}"
    if opcode == 0xA:
        return f"ROR R{R:X} , {T:X}"
    if opcode == 0xB:
        return f"JMPEQ R{R:X} , 0x{xy:02X}"
    if opcode == 0xC:
        return "HALT"
    return f"INVALID 0x{ir:04X}"


class CPU:
    def __init__(self, memory):
        self.reg = create_registers()
        self.pc = 0
        self.ir = 0
        self.memory = memory
        self.halted = False
        self.stop_reason = None
        self.steps = 0
        self.trace = []

    def step(self):
        if self.halted:
            return

        pc_before = self.pc & 0xFF
        next_addr = (pc_before + 1) & 0xFF
        self.ir = (self.memory[pc_before] << 8) | self.memory[next_addr]
        self.pc = (pc_before + 2) & 0xFF

        opcode = (self.ir >> 12) & 0xF
        R = (self.ir >> 8) & 0xF
        S = (self.ir >> 4) & 0xF
        T = self.ir & 0xF

        overflow = False
        if opcode == 2:
            self.reg[R] = self.ir & 0xFF
        elif opcode == 4:
            self.reg[T] = self.reg[S] & 0xFF
        elif opcode == 5:
            a = self.reg[S] & 0xFF
            b = self.reg[T] & 0xFF
            result = (a + b) & 0xFF
            self.reg[R] = result
            # İki değer aynı işaretliyken sonuç farklı işaretli çıkarsa two's complement taşması olur.
            overflow = ((a >> 7) & 1) == ((b >> 7) & 1) and ((result >> 7) & 1) != ((a >> 7) & 1)
        elif opcode == 7:
            self.reg[R] = (self.reg[S] | self.reg[T]) & 0xFF
        elif opcode == 8:
            self.reg[R] = (self.reg[S] & self.reg[T]) & 0xFF
        elif opcode == 9:
            self.reg[R] = (self.reg[S] ^ self.reg[T]) & 0xFF
        elif opcode == 0xA:
            count = self.ir & 0xF
            value = self.reg[R] & 0xFF
            for _ in range(count):
                lsb = value & 1
                value = ((value >> 1) | (lsb << 7)) & 0xFF
            self.reg[R] = value
        elif opcode == 0xB:
            if (self.reg[0] & 0xFF) == (self.reg[R] & 0xFF):
                self.pc = self.ir & 0xFF
        elif opcode == 0xC:
            self.pc = pc_before
            self.halted = True
            self.stop_reason = "HALT"
        else:
            self.pc = pc_before
            self.halted = True
            self.stop_reason = f"INVALID INSTRUCTION at PC={pc_before:02X}"

        ovf_text = " OVERFLOW" if overflow else ""
        self.trace.append(
            f"PC={pc_before:02X} IR={self.ir:04X} | {disassemble(self.ir)} | next_PC={self.pc:02X}{ovf_text}"
        )

        self.steps += 1
        if self.steps > 1000 and not self.halted:
            self.halted = True
            self.stop_reason = "STEP LIMIT REACHED"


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