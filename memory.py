"""
memory.py
=========
Data Memory model: a sparse, word-addressed memory used by LW/SW.

Memory is represented as a dict keyed by byte address so the demo can
show a handful of pre-populated addresses (100, 104, 108, 112) without
allocating a huge contiguous array.
"""

from typing import Dict
from constants import DEFAULT_MEMORY


class Memory:
    """Simple sparse data memory supporting word read/write."""

    def __init__(self):
        self._memory: Dict[int, int] = {}
        self.reset()

    def reset(self) -> None:
        """Reset memory to the default demonstration contents."""
        self._memory = dict(DEFAULT_MEMORY)

    def read(self, address: int) -> int:
        """Read the word at `address`, defaulting to 0 if unpopulated."""
        return self._memory.get(address, 0)

    def write(self, address: int, value: int) -> None:
        """Write `value` to the word at `address`."""
        self._memory[address] = int(value)

    def all_addresses(self) -> Dict[int, int]:
        """Return a shallow copy of all populated memory locations, sorted."""
        return dict(sorted(self._memory.items()))

    def __repr__(self) -> str:
        return f"Memory({self._memory})"
