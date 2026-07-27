"""
simulator.py
============
Simulator: orchestrates the Processor across a whole program (a list of
instruction strings). Supports running the entire program, stepping one
instruction at a time, and keeps an execution history usable for the
log panel and for exporting to a text file.

This class is still GUI-agnostic; the GUI drives it and reacts to the
ExecutionResult / StageEvent objects it returns.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from processor import Processor, ExecutionResult


@dataclass
class HistoryEntry:
    """One completed instruction's summary, used for the log & export."""
    index: int
    text: str
    result: ExecutionResult


class Simulator:
    """Drives a Processor through a loaded program instruction-by-instruction."""

    def __init__(self):
        self.processor = Processor()
        self.program: List[str] = []
        self.current_index = 0
        self.history: List[HistoryEntry] = []
        self.finished = False

    # ------------------------------------------------------------------
    def load_program(self, lines: List[str]) -> None:
        """Load a new program (list of instruction strings) and reset state."""
        self.program = [ln.strip() for ln in lines if ln.strip()]
        self.reset()

    def reset(self) -> None:
        """Reset the processor and execution pointers, keeping the loaded program."""
        self.processor.reset()
        self.current_index = 0
        self.history = []
        self.finished = False

    # ------------------------------------------------------------------
    def has_next(self) -> bool:
        return self.current_index < len(self.program) and not self.finished

    def step(self) -> Optional[ExecutionResult]:
        """
        Execute exactly one instruction (the one currently pointed to by
        current_index / processor.pc) and advance the program counter.
        Returns None if the program has already finished.
        """
        if not self.has_next():
            self.finished = True
            return None

        text = self.program[self.current_index]
        result = self.processor.execute_instruction(text, self.current_index)

        self.history.append(HistoryEntry(index=self.current_index, text=text, result=result))

        if result.error is None:
            if result.jump_taken or result.branch_taken:
                self.current_index = result.next_pc
            else:
                self.current_index += 1
            self.processor.pc = self.current_index
        else:
            # Skip the bad instruction so the simulator doesn't loop forever.
            self.current_index += 1

        if self.current_index >= len(self.program) or self.current_index < 0:
            self.finished = True

        return result

    def run_all(self, max_instructions: int = 10000) -> List[ExecutionResult]:
        """Execute the remaining program fully, returning all results in order."""
        results = []
        count = 0
        while self.has_next() and count < max_instructions:
            res = self.step()
            if res is not None:
                results.append(res)
            count += 1
        return results

    # ------------------------------------------------------------------
    def export_log_text(self) -> str:
        """Render the full execution history as a human-readable text log."""
        lines = ["Interactive Processor Datapath Simulator - Execution Log",
                 "=" * 60, ""]
        for entry in self.history:
            lines.append(f"[{entry.index}] {entry.text}")
            lines.append(f"    Type: {entry.result.instruction.itype}")
            lines.append(f"    Binary: {entry.result.instruction.binary}")
            lines.append(f"    Control Signals: {entry.result.control_signals.as_dict()}")
            for ev in entry.result.stage_events:
                lines.append(f"      {ev.stage:<10s} {ev.message}")
            if entry.result.register_writes:
                for reg, val in entry.result.register_writes.items():
                    lines.append(f"    -> R{reg} = {val}")
            if entry.result.memory_writes:
                for addr, val in entry.result.memory_writes.items():
                    lines.append(f"    -> Mem[{addr}] = {val}")
            lines.append("")
        lines.append("-" * 60)
        lines.append(f"Total instructions executed: {self.processor.instruction_count}")
        lines.append(f"ALU operations: {self.processor.alu_op_count}")
        lines.append(f"Memory reads: {self.processor.mem_read_count}")
        lines.append(f"Memory writes: {self.processor.mem_write_count}")
        lines.append(f"Final clock cycle: {self.processor.clock_cycle}")
        return "\n".join(lines)
