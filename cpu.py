"""Vole CPU core module."""

REGISTER_COUNT = 16


def create_registers():
    return [0] * REGISTER_COUNT
class CPU:
    def __init__(self,memory):
        self.reg = create_registers()
        self.pc = 0
        self.ir = 0
        self.memory = memory
        self.halted = False
    def step(self):
        self.ir = (self.memory[self.pc]<<8) | (self.memory[self.pc + 1])
        self.pc += 2
        opcode =  ( self.ir >> 12 ) & 0xF
        R = (self.ir >> 8) & 0xF
        S = (self.ir >> 4) & 0xF
        T = self.ir & 0xF
        if opcode == 2:
            self.reg[R] = self.ir & 0xFF
        elif opcode == 4:
            self.reg[T] = self.reg[S]
        elif opcode == 5:
            self.reg[R] = (self.reg[S] + self.reg[T]) & 0xFF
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
mem = [0] * 256
mem[0] = 0x20
mem[1] = 0x05
cpu = CPU(mem)
cpu.step()
print(cpu.reg[0])