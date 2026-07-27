"""
processor.py
============
Processor: the top-level model that wires together the RegisterFile,
Memory, ALU, ControlUnit and InstructionDecoder to execute one
instruction at a time, producing a stage-by-stage trace suitable for
driving the GUI's animation and log panel.

This class purposefully does NOT touch Tkinter -- it is the "Model" in
the MVC split, fully unit-testable on its own.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from alu import ALU
from registers import RegisterFile
from memory import Memory
from control_unit import ControlUnit, ControlSignals
from decoder import InstructionDecoder, Instruction, DecodeError
from constants import STAGES


@dataclass
class StageEvent:
    """One micro-step of execution, used to drive the datapath animation."""
    stage: str
    message: str
    active_components: tuple = field(default_factory=tuple)
    wire: Optional[tuple] = None  # (src, dst) component pair to pulse


@dataclass
class ExecutionResult:
    """Full result of executing a single instruction."""
    instruction: Instruction
    control_signals: ControlSignals
    stage_events: List[StageEvent]
    register_writes: dict            # {reg_index: new_value}
    memory_writes: dict               # {address: new_value}
    branch_taken: bool = False
    jump_taken: bool = False
    next_pc: Optional[int] = None
    alu_result: Optional[int] = None
    error: Optional[str] = None


class Processor:
    """Top-level CPU model tying together all functional units."""

    def __init__(self):
        self.register_file = RegisterFile()
        self.memory = Memory()
        self.alu = ALU()
        self.control_unit = ControlUnit()
        self.decoder = InstructionDecoder()

        self.pc = 0
        self.clock_cycle = 0

        # Statistics
        self.instruction_count = 0
        self.alu_op_count = 0
        self.mem_read_count = 0
        self.mem_write_count = 0

    # ------------------------------------------------------------------
    def reset(self) -> None:
        """Reset the entire processor state to power-on defaults."""
        self.register_file.reset()
        self.memory.reset()
        self.pc = 0
        self.clock_cycle = 0
        self.instruction_count = 0
        self.alu_op_count = 0
        self.mem_read_count = 0
        self.mem_write_count = 0

    # ------------------------------------------------------------------
    def decode_only(self, text: str) -> Instruction:
        """Decode without executing -- used for live preview in the GUI."""
        return self.decoder.parse(text)

    # ------------------------------------------------------------------
    def execute_instruction(self, text: str, program_counter_index: int = 0) -> ExecutionResult:
        """
        Fully execute one instruction through Fetch/Decode/Execute/
        Memory/Writeback, returning an ExecutionResult with a list of
        StageEvents the GUI can play back one at a time.
        """
        events: List[StageEvent] = []
        try:
            instruction = self.decoder.parse(text)
        except DecodeError as exc:
            return ExecutionResult(
                instruction=Instruction(raw_text=text, opcode="?", itype="Unknown"),
                control_signals=ControlSignals(0, 0, 0, 0, 0, 0, 0, "NONE"),
                stage_events=[StageEvent("ERROR", str(exc))],
                register_writes={},
                memory_writes={},
                error=str(exc),
            )

        control = self.control_unit.generate(instruction.opcode)

        # ---------------- FETCH ----------------
        events.append(StageEvent(
            "FETCH",
            f"PC={program_counter_index}: Fetching '{instruction.raw_text}' from Instruction Memory.",
            active_components=("PC", "INSTR_MEM", "ADDER_PC4"),
            wire=("INSTR_MEM", "REG_FILE"),
        ))

        # ---------------- DECODE ----------------
        decode_msgs = [f"Decoded opcode={instruction.opcode} ({instruction.itype})."]
        rs_val = self.register_file.read(instruction.rs) if instruction.rs is not None else None
        rt_val = self.register_file.read(instruction.rt) if instruction.rt is not None else None
        if instruction.rs is not None:
            decode_msgs.append(f"Read R{instruction.rs} = {rs_val}")
        if instruction.rt is not None:
            decode_msgs.append(f"Read R{instruction.rt} = {rt_val}")
        decode_msgs.append(f"Control signals generated: {control.as_dict()}")
        events.append(StageEvent(
            "DECODE",
            "  |  ".join(decode_msgs),
            active_components=("REG_FILE", "CONTROL_UNIT", "SIGN_EXTEND"),
            wire=("REG_FILE", "ALU"),
        ))

        # ---------------- EXECUTE ----------------
        alu_result = None
        branch_taken = False
        jump_taken = False
        next_pc = program_counter_index + 1

        if instruction.opcode in ("ADD", "SUB", "AND", "OR", "XOR", "SLT"):
            operand_b = rt_val
            res = self.alu.compute(rs_val, operand_b, control.alu_op)
            alu_result = res.result
            self.alu_op_count += 1
            events.append(StageEvent(
                "EXECUTE",
                f"ALU: {rs_val} {control.alu_op} {operand_b} = {alu_result}",
                active_components=("ALU", "MUX_ALUSRC"),
                wire=("MUX_ALUSRC", "ALU"),
            ))
        elif instruction.opcode in ("LW", "SW"):
            res = self.alu.compute(rs_val, instruction.immediate, control.alu_op)
            alu_result = res.result
            self.alu_op_count += 1
            events.append(StageEvent(
                "EXECUTE",
                f"ALU computes effective address: {rs_val} + {instruction.immediate} = {alu_result}",
                active_components=("ALU", "MUX_ALUSRC", "SIGN_EXTEND"),
                wire=("SIGN_EXTEND", "MUX_ALUSRC"),
            ))
        elif instruction.opcode in ("BEQ", "BNE"):
            res = self.alu.compute(rs_val, rt_val, control.alu_op)
            alu_result = res.result
            self.alu_op_count += 1
            if instruction.opcode == "BEQ":
                branch_taken = res.zero
            else:
                branch_taken = not res.zero
            if branch_taken:
                next_pc = program_counter_index + 1 + instruction.immediate
            events.append(StageEvent(
                "EXECUTE",
                (f"ALU compares R{instruction.rs}({rs_val}) and R{instruction.rt}({rt_val}) -> "
                 f"{'BRANCH TAKEN' if branch_taken else 'not taken'}"),
                active_components=("ALU", "ADDER_BRANCH", "SHIFT_LEFT"),
                wire=("ALU", "ADDER_BRANCH"),
            ))
        elif instruction.opcode == "J":
            jump_taken = True
            next_pc = instruction.immediate
            events.append(StageEvent(
                "EXECUTE",
                f"Jump target computed directly from instruction: PC <- {next_pc}",
                active_components=("MUX_PC",),
                wire=("MUX_PC", "PC"),
            ))
        else:
            events.append(StageEvent("EXECUTE", "No ALU operation required."))

        # ---------------- MEMORY ----------------
        mem_writes = {}
        loaded_value = None
        if instruction.opcode == "LW":
            loaded_value = self.memory.read(alu_result)
            self.mem_read_count += 1
            events.append(StageEvent(
                "MEMORY",
                f"MemRead: Data Memory[{alu_result}] = {loaded_value}",
                active_components=("DATA_MEM",),
                wire=("ALU", "DATA_MEM"),
            ))
        elif instruction.opcode == "SW":
            store_value = rt_val if instruction.rt is not None else self.register_file.read(instruction.rd)
            mem_writes[alu_result] = store_value
            self.mem_write_count += 1
            events.append(StageEvent(
                "MEMORY",
                f"MemWrite: Data Memory[{alu_result}] <- {store_value}",
                active_components=("DATA_MEM",),
                wire=("ALU", "DATA_MEM"),
            ))
        else:
            events.append(StageEvent("MEMORY", "No memory access required for this instruction.",
                                      active_components=()))

        # ---------------- WRITEBACK ----------------
        reg_writes = {}
        if control.reg_write:
            if instruction.opcode == "LW":
                write_val = loaded_value
                dest = instruction.rd
            else:
                write_val = alu_result
                dest = instruction.rd
            if dest is not None:
                reg_writes[dest] = write_val
                events.append(StageEvent(
                    "WRITEBACK",
                    f"WriteBack: R{dest} <- {write_val}",
                    active_components=("MUX_MEMTOREG", "WRITE_BACK", "REG_FILE"),
                    wire=("WRITE_BACK", "REG_FILE"),
                ))
        else:
            events.append(StageEvent("WRITEBACK", "RegWrite = 0, no register updated.",
                                      active_components=("MUX_PC",)))

        # Commit state changes now that the whole instruction has been modeled.
        for reg_idx, val in reg_writes.items():
            self.register_file.write(reg_idx, val)
        for addr, val in mem_writes.items():
            self.memory.write(addr, val)

        self.clock_cycle += len(STAGES)
        self.instruction_count += 1

        return ExecutionResult(
            instruction=instruction,
            control_signals=control,
            stage_events=events,
            register_writes=reg_writes,
            memory_writes=mem_writes,
            branch_taken=branch_taken,
            jump_taken=jump_taken,
            next_pc=next_pc,
            alu_result=alu_result,
        )
