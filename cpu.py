"""Vole CPU core module."""

REGISTER_COUNT = 16


def create_registers():
    return [0] * REGISTER_COUNT
class CPU:
    def __init__(self, memory):
        self.reg = create_registers()
        self.pc = 0
        self.ir = 0
        self.memory = memory
        self.halted = False
        self.stop_reason = None
        self.steps = 0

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