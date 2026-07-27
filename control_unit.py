"""
control_unit.py
================
ControlUnit: derives the set of control signals for a given decoded
instruction, driving the rest of the datapath (ALU source mux, memory
read/write enables, write-back mux, branch/jump logic).
"""

from dataclasses import dataclass
from constants import CONTROL_SIGNAL_TABLE, ALU_OP_FOR_INSTRUCTION


@dataclass
class ControlSignals:
    """Bundle of control signals produced for one instruction."""
    reg_write: int
    mem_read: int
    mem_write: int
    alu_src: int
    mem_to_reg: int
    branch: int
    jump: int
    alu_op: str

    def as_dict(self) -> dict:
        return {
            "RegWrite": self.reg_write,
            "MemRead": self.mem_read,
            "MemWrite": self.mem_write,
            "ALUSrc": self.alu_src,
            "MemtoReg": self.mem_to_reg,
            "Branch": self.branch,
            "Jump": self.jump,
            "ALUOp": self.alu_op,
        }


class ControlUnit:
    """Generates control signals for each supported opcode."""

    def generate(self, opcode: str) -> ControlSignals:
        opcode = opcode.upper()
        if opcode not in CONTROL_SIGNAL_TABLE:
            raise ValueError(f"No control signal mapping for opcode '{opcode}'")

        reg_write, mem_read, mem_write, alu_src, mem_to_reg, branch, jump = (
            CONTROL_SIGNAL_TABLE[opcode]
        )
        alu_op = ALU_OP_FOR_INSTRUCTION[opcode]

        return ControlSignals(
            reg_write=reg_write,
            mem_read=mem_read,
            mem_write=mem_write,
            alu_src=alu_src,
            mem_to_reg=mem_to_reg,
            branch=branch,
            jump=jump,
            alu_op=alu_op,
        )
