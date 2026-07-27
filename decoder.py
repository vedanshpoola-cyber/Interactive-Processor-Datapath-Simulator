"""
decoder.py
==========
InstructionDecoder: parses a human-readable assembly line (e.g.
"ADD R1,R2,R3" or "LW R7,8(R2)") into a structured Instruction object,
and produces an illustrative 32-bit binary encoding for the decode panel.

The parser is intentionally forgiving about whitespace so students can
type instructions naturally.
"""

import re
from dataclasses import dataclass, field
from typing import Optional

from constants import (
    ALL_OPCODES,
    R_TYPE,
    I_TYPE_MEM,
    I_TYPE_BRANCH,
    J_TYPE,
    INSTRUCTION_TYPE,
    OPCODE_BINARY,
    FUNCT_BINARY,
)

REGISTER_PATTERN = re.compile(r"^R(\d+)$", re.IGNORECASE)
MEM_OPERAND_PATTERN = re.compile(r"^(-?\d+)\(R(\d+)\)$", re.IGNORECASE)


class DecodeError(ValueError):
    """Raised when an instruction string cannot be parsed."""


@dataclass
class Instruction:
    """Structured representation of a single decoded instruction."""
    raw_text: str
    opcode: str
    itype: str
    rd: Optional[int] = None       # destination register (R-type / LW)
    rs: Optional[int] = None       # source register 1
    rt: Optional[int] = None       # source register 2 (R-type / SW / branch)
    immediate: Optional[int] = None  # immediate / offset / branch target
    binary: str = field(default="")

    def operands_str(self) -> str:
        parts = []
        if self.rd is not None:
            parts.append(f"rd=R{self.rd}")
        if self.rs is not None:
            parts.append(f"rs=R{self.rs}")
        if self.rt is not None:
            parts.append(f"rt=R{self.rt}")
        if self.immediate is not None:
            parts.append(f"imm={self.immediate}")
        return ", ".join(parts)


class InstructionDecoder:
    """Parses assembly-style text into Instruction objects."""

    def parse(self, text: str) -> Instruction:
        """
        Parse a single instruction line.

        Supported forms:
            ADD Rd,Rs,Rt   SUB/AND/OR/XOR/SLT Rd,Rs,Rt
            LW Rt,offset(Rs)
            SW Rt,offset(Rs)
            BEQ Rs,Rt,offset   BNE Rs,Rt,offset
            J target
        """
        if not text or not text.strip():
            raise DecodeError("Empty instruction.")

        cleaned = text.strip().upper()
        tokens = re.split(r"\s+", cleaned, maxsplit=1)
        opcode = tokens[0]

        if opcode not in ALL_OPCODES:
            raise DecodeError(
                f"Unknown instruction '{opcode}'. Supported: {', '.join(ALL_OPCODES)}"
            )

        operand_str = tokens[1] if len(tokens) > 1 else ""
        operands = [o.strip() for o in operand_str.split(",") if o.strip() != ""]

        if opcode in R_TYPE:
            instr = self._parse_r_type(cleaned, opcode, operands)
        elif opcode in I_TYPE_MEM:
            instr = self._parse_mem_type(cleaned, opcode, operands)
        elif opcode in I_TYPE_BRANCH:
            instr = self._parse_branch_type(cleaned, opcode, operands)
        elif opcode in J_TYPE:
            instr = self._parse_j_type(cleaned, opcode, operands)
        else:
            raise DecodeError(f"Unhandled opcode '{opcode}'.")

        instr.binary = self._encode_binary(instr)
        return instr

    # ------------------------------------------------------------------
    # Per-type parsing helpers
    # ------------------------------------------------------------------
    def _parse_r_type(self, raw, opcode, operands) -> Instruction:
        if len(operands) != 3:
            raise DecodeError(f"{opcode} requires 3 operands: {opcode} Rd,Rs,Rt")
        rd = self._reg(operands[0])
        rs = self._reg(operands[1])
        rt = self._reg(operands[2])
        return Instruction(raw_text=raw, opcode=opcode, itype=INSTRUCTION_TYPE[opcode],
                            rd=rd, rs=rs, rt=rt)

    def _parse_mem_type(self, raw, opcode, operands) -> Instruction:
        if len(operands) != 2:
            raise DecodeError(f"{opcode} requires 2 operands: {opcode} Rt,offset(Rs)")
        rt = self._reg(operands[0])
        offset, rs = self._mem_operand(operands[1])
        return Instruction(raw_text=raw, opcode=opcode, itype=INSTRUCTION_TYPE[opcode],
                            rd=rt, rs=rs, immediate=offset)

    def _parse_branch_type(self, raw, opcode, operands) -> Instruction:
        if len(operands) != 3:
            raise DecodeError(f"{opcode} requires 3 operands: {opcode} Rs,Rt,offset")
        rs = self._reg(operands[0])
        rt = self._reg(operands[1])
        imm = self._imm(operands[2])
        return Instruction(raw_text=raw, opcode=opcode, itype=INSTRUCTION_TYPE[opcode],
                            rs=rs, rt=rt, immediate=imm)

    def _parse_j_type(self, raw, opcode, operands) -> Instruction:
        if len(operands) != 1:
            raise DecodeError(f"{opcode} requires 1 operand: {opcode} target")
        target = self._imm(operands[0])
        return Instruction(raw_text=raw, opcode=opcode, itype=INSTRUCTION_TYPE[opcode],
                            immediate=target)

    # ------------------------------------------------------------------
    # Token helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _reg(token: str) -> int:
        match = REGISTER_PATTERN.match(token.strip())
        if not match:
            raise DecodeError(f"Invalid register operand '{token}'. Expected format: R<n>")
        index = int(match.group(1))
        if not (0 <= index < 32):
            raise DecodeError(f"Register out of range: {token}")
        return index

    @staticmethod
    def _imm(token: str) -> int:
        try:
            return int(token.strip())
        except ValueError:
            raise DecodeError(f"Invalid immediate/offset '{token}'.")

    @staticmethod
    def _mem_operand(token: str):
        match = MEM_OPERAND_PATTERN.match(token.strip())
        if not match:
            raise DecodeError(
                f"Invalid memory operand '{token}'. Expected format: offset(Rs), e.g. 8(R2)"
            )
        offset = int(match.group(1))
        base_reg = int(match.group(2))
        return offset, base_reg

    # ------------------------------------------------------------------
    # Binary encoding (illustrative, MIPS-inspired 32-bit layout)
    # ------------------------------------------------------------------
    @staticmethod
    def _bits(value: int, width: int) -> str:
        if value < 0:
            value = (1 << width) + value  # two's complement representation
        return format(value & ((1 << width) - 1), f"0{width}b")

    def _encode_binary(self, instr: Instruction) -> str:
        opcode_bits = OPCODE_BINARY[instr.opcode]

        if instr.opcode in R_TYPE:
            rs = self._bits(instr.rs, 5)
            rt = self._bits(instr.rt, 5)
            rd = self._bits(instr.rd, 5)
            shamt = self._bits(0, 5)
            funct = FUNCT_BINARY[instr.opcode]
            return f"{opcode_bits} {rs} {rt} {rd} {shamt} {funct}"

        if instr.opcode in I_TYPE_MEM:
            rs = self._bits(instr.rs, 5)
            rt = self._bits(instr.rd, 5)  # target register stored in rd
            imm = self._bits(instr.immediate, 16)
            return f"{opcode_bits} {rs} {rt} {imm}"

        if instr.opcode in I_TYPE_BRANCH:
            rs = self._bits(instr.rs, 5)
            rt = self._bits(instr.rt, 5)
            imm = self._bits(instr.immediate, 16)
            return f"{opcode_bits} {rs} {rt} {imm}"

        if instr.opcode in J_TYPE:
            target = self._bits(instr.immediate, 26)
            return f"{opcode_bits} {target}"

        return opcode_bits
