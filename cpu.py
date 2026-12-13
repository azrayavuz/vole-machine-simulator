"""Vole CPU core module."""

REGISTER_COUNT = 16


def create_registers():
    return [0] * REGISTER_COUNT
def disassemble(ir):
    opcode = (ir>>12) & 0xF
    R = (ir>>8) & 0xF
    S = (ir>>4) & 0xF
    T = ir & 0xF
    xy = ir & 0xFF

    if opcode == 2:
        return f"LOAD R{R} = 0x{xy:02X}"
    if opcode == 4:
        return f"MOVE R{S} , R{T}"
    if opcode == 5:
        return f"ADD R{R} , R{S} , R{T}"
    if opcode == 7:
        return f"OR R{R} , R{S} , R{T}"
    if opcode == 8:
        return f"AND R{R} , R{S} , R{T}"
    if opcode == 9:
        return f"XOR R{R} , R{S} , R{T}"
    if opcode == 0xA:
        return f"ROR R{R} , {T}"
    if opcode == 0xB:
        return f"JMPEQ R{R} , 0x{xy:02X}"
    if opcode == 0xC:
        return f"HALT"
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

        pc_before = self.pc
        next_addr = (self.pc + 1) & 0xFF
        self.ir = (self.memory[self.pc] << 8) | self.memory[next_addr]
        self.pc = (self.pc + 2) & 0xFF

        opcode = (self.ir >> 12) & 0xF
        R = (self.ir >> 8) & 0xF
        S = (self.ir >> 4) & 0xF
        T = self.ir & 0xF

        overflow = False
        if opcode == 2:
            self.reg[R] = self.ir & 0xFF
        elif opcode == 4:
            self.reg[T] = self.reg[S]
        elif opcode == 5:
            a = self.reg[S]
            b = self.reg[T]
            result = (a + b) & 0xFF
            self.reg[R] = result
            overflow = ((a>>7) & 1) == ((b>>7) & 1) and ((result>>7) & 1) != ((a>>7) & 1) # overflow gerçekleşmesi için iki değerin de aynı işaretli olması gerekiyor.
                                                                                          # bu koşul sağlanıyorken sonuç değerlerden farklı işaretli ise taşma olmuştur.
        elif opcode == 7:
            self.reg[R] = (self.reg[S] | self.reg[T]) & 0xFF
        elif opcode == 8:
            self.reg[R] = (self.reg[S] & self.reg[T]) & 0xFF
        elif opcode == 9:
            self.reg[R] = (self.reg[S] ^ self.reg[T]) & 0xFF
        elif opcode == 0xA:
            count = self.ir & 0xF
            value = self.reg[R]
            for _ in range(count):
                lsb = value & 1
                value = ((value >> 1) | (lsb << 7)) & 0xFF
            self.reg[R] = value
        elif opcode == 0xB:
            if self.reg[0] == self.reg[R]:
                self.pc = self.ir & 0xFF
        elif opcode == 0xC:
            self.halted = True
            self.stop_reason = "HALT"
        else:
            self.halted = True
            self.stop_reason = f"INVALID INSTRUCTION at PC={pc_before:02X}"

        ovf_text = " OVERFLOW" if overflow else ""
        self.trace.append(
            f"PC={pc_before:02X} IR={self.ir:04X} | {disassemble(self.ir)} | next_PC={self.pc:02X}{ovf_text}"
        )

        self.steps += 1
        if self.steps >= 1000 and not self.halted:
            self.halted = True
            self.stop_reason = "STEP LIMIT REACHED"


if __name__ == "__main__":
    mem = [0] * 256
    mem[0] = 0x20
    mem[1] = 0x05
    cpu = CPU(mem)
    cpu.step()
    print(cpu.reg[0])