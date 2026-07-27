"""
alu.py
======
Arithmetic Logic Unit (ALU) model.

The ALU is a pure computation unit: given two operands and a symbolic
operation code it returns a result and a zero flag (used by branch
instructions). It has no knowledge of registers, memory, or control
signals -- keeping it a small, independently testable unit, consistent
with the MVC-style separation used across this project.
"""

from dataclasses import dataclass


@dataclass
class ALUResult:
    """Container for the outcome of a single ALU operation."""
    result: int
    zero: bool
    operation: str
    operand_a: int
    operand_b: int


class ALU:
    """Simulates a simple integer Arithmetic Logic Unit."""

    SUPPORTED_OPS = ("ADD", "SUB", "AND", "OR", "XOR", "SLT", "NONE")

    def compute(self, operand_a: int, operand_b: int, operation: str) -> ALUResult:
        """
        Perform the requested operation on two integer operands.

        Args:
            operand_a: first operand (typically read from a register).
            operand_b: second operand (register or sign-extended immediate).
            operation: symbolic ALU operation, one of SUPPORTED_OPS.

        Returns:
            ALUResult describing the computed value and the zero flag.
        """
        operation = operation.upper()
        if operation not in self.SUPPORTED_OPS:
            raise ValueError(f"Unsupported ALU operation: {operation}")

        if operation == "ADD":
            result = operand_a + operand_b
        elif operation == "SUB":
            result = operand_a - operand_b
        elif operation == "AND":
            result = operand_a & operand_b
        elif operation == "OR":
            result = operand_a | operand_b
        elif operation == "XOR":
            result = operand_a ^ operand_b
        elif operation == "SLT":
            result = 1 if operand_a < operand_b else 0
        else:  # NONE - used for jump instructions that bypass the ALU
            result = 0

        return ALUResult(
            result=result,
            zero=(result == 0),
            operation=operation,
            operand_a=operand_a,
            operand_b=operand_b,
        )
