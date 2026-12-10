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
        if opcode == 2:
            self.reg[R] = self.ir & 0xFF
mem = [0] * 256
mem[0] = 0x20
mem[1] = 0x05
cpu = CPU(mem)
cpu.step()
print(cpu.reg[0])