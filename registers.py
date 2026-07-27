"""
registers.py
============
RegisterFile model: 32 general-purpose registers (R0-R31).

R0 is conventionally hard-wired to zero on real architectures, but this
educational simulator allows editing it too (with a soft warning surfaced
by the GUI) so students can observe what happens either way.
"""

from typing import Dict
from constants import NUM_REGISTERS, DEFAULT_REGISTER_VALUES


class RegisterFile:
    """Holds and manipulates the processor's general-purpose registers."""

    def __init__(self):
        self._registers: Dict[int, int] = {i: 0 for i in range(NUM_REGISTERS)}
        self.reset()

    def reset(self) -> None:
        """Reset all registers to their default demonstration values."""
        for i in range(NUM_REGISTERS):
            self._registers[i] = DEFAULT_REGISTER_VALUES.get(i, 0)

    def read(self, index: int) -> int:
        """Read the value stored in register `index` (0-31)."""
        self._validate_index(index)
        return self._registers[index]

    def write(self, index: int, value: int) -> None:
        """Write `value` into register `index` (0-31)."""
        self._validate_index(index)
        self._registers[index] = int(value)

    def all_registers(self) -> Dict[int, int]:
        """Return a shallow copy of the full register bank."""
        return dict(self._registers)

    @staticmethod
    def _validate_index(index: int) -> None:
        if not (0 <= index < NUM_REGISTERS):
            raise IndexError(f"Register index out of range: R{index}")

    def __repr__(self) -> str:
        return f"RegisterFile({self._registers})"
