"""
constants.py
============
Central location for all constant values used across the Interactive
Processor Datapath Simulator: instruction sets, control-signal tables,
color palettes for the datapath canvas, and default program/register/
memory contents.

Keeping these values in a single module avoids "magic numbers" scattered
throughout the codebase and makes the simulator easy to re-theme or
re-target to a different instruction set.
"""

# --------------------------------------------------------------------------
# Application metadata
# --------------------------------------------------------------------------
APP_TITLE = "Interactive Processor Datapath Simulator and Control Signal Generator"
WINDOW_TITLE = "Interactive Processor Datapath Simulator"
WINDOW_SIZE = "1400x900"

# --------------------------------------------------------------------------
# Supported instruction mnemonics
# --------------------------------------------------------------------------
R_TYPE = ("ADD", "SUB", "AND", "OR", "XOR", "SLT")
I_TYPE_MEM = ("LW", "SW")
I_TYPE_BRANCH = ("BEQ", "BNE")
J_TYPE = ("J",)

ALL_OPCODES = R_TYPE + I_TYPE_MEM + I_TYPE_BRANCH + J_TYPE

# Human readable instruction "type" classification, used in the decode panel.
INSTRUCTION_TYPE = {}
for _op in R_TYPE:
    INSTRUCTION_TYPE[_op] = "R-Type"
for _op in I_TYPE_MEM:
    INSTRUCTION_TYPE[_op] = "I-Type (Memory)"
for _op in I_TYPE_BRANCH:
    INSTRUCTION_TYPE[_op] = "I-Type (Branch)"
for _op in J_TYPE:
    INSTRUCTION_TYPE[_op] = "J-Type"

# 6-bit "opcode" field used purely for the educational binary display.
OPCODE_BINARY = {
    "ADD": "000000",
    "SUB": "000000",
    "AND": "000000",
    "OR":  "000000",
    "XOR": "000000",
    "SLT": "000000",
    "LW":  "100011",
    "SW":  "101011",
    "BEQ": "000100",
    "BNE": "000101",
    "J":   "000010",
}

# 6-bit "funct" field for R-type instructions (MIPS-inspired, for education).
FUNCT_BINARY = {
    "ADD": "100000",
    "SUB": "100010",
    "AND": "100100",
    "OR":  "100101",
    "XOR": "100110",
    "SLT": "101010",
}

# ALUOp field shown in the control-signal panel (symbolic, matches ALU class).
ALU_OP_FOR_INSTRUCTION = {
    "ADD": "ADD",
    "SUB": "SUB",
    "AND": "AND",
    "OR":  "OR",
    "XOR": "XOR",
    "SLT": "SLT",
    "LW":  "ADD",
    "SW":  "ADD",
    "BEQ": "SUB",
    "BNE": "SUB",
    "J":   "NONE",
}

# --------------------------------------------------------------------------
# Control signal table: RegWrite, MemRead, MemWrite, ALUSrc, MemtoReg,
# Branch, Jump, ALUOp (symbolic string, see ALU_OP_FOR_INSTRUCTION above)
# --------------------------------------------------------------------------
CONTROL_SIGNAL_TABLE = {
    # opcode : (RegWrite, MemRead, MemWrite, ALUSrc, MemtoReg, Branch, Jump)
    "ADD": (1, 0, 0, 0, 0, 0, 0),
    "SUB": (1, 0, 0, 0, 0, 0, 0),
    "AND": (1, 0, 0, 0, 0, 0, 0),
    "OR":  (1, 0, 0, 0, 0, 0, 0),
    "XOR": (1, 0, 0, 0, 0, 0, 0),
    "SLT": (1, 0, 0, 0, 0, 0, 0),
    "LW":  (1, 1, 0, 1, 1, 0, 0),
    "SW":  (0, 0, 1, 1, 0, 0, 0),
    "BEQ": (0, 0, 0, 0, 0, 1, 0),
    "BNE": (0, 0, 0, 0, 0, 1, 0),
    "J":   (0, 0, 0, 0, 0, 0, 1),
}

CONTROL_SIGNAL_NAMES = (
    "RegWrite", "MemRead", "MemWrite", "ALUSrc", "MemtoReg", "Branch", "Jump"
)

# --------------------------------------------------------------------------
# Pipeline stages
# --------------------------------------------------------------------------
STAGES = ("FETCH", "DECODE", "EXECUTE", "MEMORY", "WRITEBACK")

STAGE_DESCRIPTIONS = {
    "FETCH": "Fetch instruction from Instruction Memory using PC.",
    "DECODE": "Decode opcode/operands, read Register File, generate control signals.",
    "EXECUTE": "ALU performs the operation on the operands.",
    "MEMORY": "Access Data Memory (load/store) if required.",
    "WRITEBACK": "Write ALU/Memory result back into the Register File.",
}

# --------------------------------------------------------------------------
# Datapath component identifiers (used as canvas tags)
# --------------------------------------------------------------------------
COMPONENTS = (
    "PC",
    "INSTR_MEM",
    "CONTROL_UNIT",
    "REG_FILE",
    "ALU",
    "DATA_MEM",
    "SIGN_EXTEND",
    "SHIFT_LEFT",
    "MUX_ALUSRC",
    "MUX_MEMTOREG",
    "MUX_PC",
    "ADDER_PC4",
    "ADDER_BRANCH",
    "WRITE_BACK",
)

# Which components "light up" (glow) during each pipeline stage.
STAGE_ACTIVE_COMPONENTS = {
    "FETCH":     ("PC", "INSTR_MEM", "ADDER_PC4"),
    "DECODE":    ("REG_FILE", "CONTROL_UNIT", "SIGN_EXTEND", "SHIFT_LEFT"),
    "EXECUTE":   ("ALU", "MUX_ALUSRC", "ADDER_BRANCH"),
    "MEMORY":    ("DATA_MEM",),
    "WRITEBACK": ("MUX_MEMTOREG", "WRITE_BACK", "REG_FILE", "MUX_PC"),
}

# --------------------------------------------------------------------------
# Color palette
# --------------------------------------------------------------------------
COLOR_IDLE = "#6c757d"        # gray - inactive component
COLOR_ACTIVE = "#2ecc71"      # green - active/glowing component
COLOR_ACTIVE_BORDER = "#27ae60"
COLOR_ARROW_IDLE = "#adb5bd"
COLOR_ARROW_ACTIVE = "#00c2ff"
COLOR_TEXT_LIGHT = "#f8f9fa"
COLOR_TEXT_DARK = "#212529"
COLOR_PULSE = "#ffd166"       # animated data-flow pulse dot

# --------------------------------------------------------------------------
# Default register / memory state
# --------------------------------------------------------------------------
NUM_REGISTERS = 32

DEFAULT_REGISTER_VALUES = {
    0: 0,
    1: 0,
    2: 10,
    3: 20,
}

DEFAULT_MEMORY = {
    100: 25,
    104: 60,
    108: 80,
    112: 45,
}

# --------------------------------------------------------------------------
# Sample program loaded via "Load Sample Program"
# --------------------------------------------------------------------------
SAMPLE_PROGRAM = [
    "ADD R1,R2,R3",
    "SUB R4,R3,R2",
    "AND R5,R2,R3",
    "OR R6,R2,R3",
    "LW R7,8(R2)",
    "SW R1,100(R0)",
    "BEQ R2,R2,2",
    "SLT R8,R2,R3",
    "J 0",
]

# --------------------------------------------------------------------------
# Timing
# --------------------------------------------------------------------------
DEFAULT_STAGE_DELAY_MS = 800
MIN_STAGE_DELAY_MS = 100
MAX_STAGE_DELAY_MS = 2000
