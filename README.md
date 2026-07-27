<div align="center">

# Interactive Processor Datapath Simulator

### A visual CPU datapath simulator and control signal generator for COA learning.

<br/>

![Status](https://img.shields.io/badge/STATUS-READY-10b981?style=for-the-badge&labelColor=0f172a)
![Python](https://img.shields.io/badge/PYTHON-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=0f172a)
![GUI](https://img.shields.io/badge/GUI-TKINTER%20%2B%20TTKBOOTSTRAP-2563eb?style=for-the-badge&labelColor=0f172a)
![Architecture](https://img.shields.io/badge/ARCHITECTURE-MVC-f59e0b?style=for-the-badge&labelColor=0f172a)

<br/>

> A desktop simulator that shows how simplified MIPS-style instructions move through a single-cycle processor datapath.
> It combines instruction decoding, live control signal generation, register and memory updates, datapath highlighting,
> animated data movement, and step-by-step execution logs in one interactive application.

<br/>

</div>

---

## What Is This?

This project is an **Interactive Processor Datapath Simulator and Control Signal Generator** built with **Python, Tkinter, and ttkbootstrap**.

It is designed for **Computer Organization and Architecture (COA)** students, lab demonstrations, and academic project presentations. Instead of only showing final register values, the simulator visualizes the full instruction journey:

- **Fetch** the instruction from instruction memory.
- **Decode** opcode, registers, immediates, and instruction type.
- **Execute** ALU operations and branch comparisons.
- **Access Memory** for load and store instructions.
- **Write Back** results into the register file.
- **Generate Control Signals** automatically for every supported instruction.

---

## Key Features

| Feature | Description |
|---|---|
| Visual Datapath | Interactive canvas showing PC, instruction memory, control unit, register file, ALU, data memory, multiplexers, adders, sign extend, and write-back path. |
| Step Execution | Run one instruction stage at a time to understand how data flows through the processor. |
| Full Program Run | Execute a complete assembly program with automatic UI updates. |
| Live Control Signals | Displays `RegWrite`, `MemRead`, `MemWrite`, `ALUSrc`, `MemtoReg`, `Branch`, `Jump`, and `ALUOp`. |
| Register File Viewer | View and edit registers `R0` to `R31` directly from the GUI. |
| Data Memory Viewer | Inspect and edit memory values while testing load/store behavior. |
| Animated Data Flow | Active datapath components glow and animated pulse dots show movement along wires. |
| Execution Log | Tracks each instruction, stage, result, and control behavior. |
| Export Log | Save the full execution log as a `.txt` file. |
| Presentation Mode | Fullscreen datapath view for demos and classroom explanations. |
| Theme Support | Switch between light and dark UI themes. |

---

## Supported Instructions

The simulator supports a simplified MIPS-inspired instruction set:

| Type | Instructions |
|---|---|
| R-Type | `ADD`, `SUB`, `AND`, `OR`, `XOR`, `SLT` |
| Memory | `LW`, `SW` |
| Branch | `BEQ`, `BNE` |
| Jump | `J` |

### Instruction Syntax

```asm
ADD Rd,Rs,Rt         # Rd = Rs + Rt
SUB Rd,Rs,Rt         # Rd = Rs - Rt
AND Rd,Rs,Rt         # Rd = Rs & Rt
OR  Rd,Rs,Rt         # Rd = Rs | Rt
XOR Rd,Rs,Rt         # Rd = Rs ^ Rt
SLT Rd,Rs,Rt         # Rd = 1 if Rs < Rt else 0

LW  Rt,offset(Rs)    # Rt = Memory[Rs + offset]
SW  Rt,offset(Rs)    # Memory[Rs + offset] = Rt

BEQ Rs,Rt,offset     # if Rs == Rt: PC = PC + 1 + offset
BNE Rs,Rt,offset     # if Rs != Rt: PC = PC + 1 + offset
J   target           # PC = target instruction index
```

---

## Architecture

The codebase follows a clean **Model-View-Controller style** structure.

### Model

Core processor logic with no GUI dependency:

- `alu.py` - arithmetic and logical operations
- `registers.py` - 32-register register file
- `memory.py` - sparse word-addressed data memory
- `control_unit.py` - control signal generation
- `decoder.py` - assembly parser and binary encoder
- `processor.py` - connects ALU, registers, memory, decoder, and control unit
- `simulator.py` - program loading, stepping, execution flow, and logging

### View and Controller

GUI and user interaction:

- `gui.py` - application window, panels, controls, shortcuts, and event handlers
- `datapath.py` - canvas-based datapath drawing, highlighting, and animation
- `main.py` - application entry point

---

## Project Structure

```text
interactive-processor-datapath-simulator/
|-- main.py              # Entry point
|-- gui.py               # Tkinter/ttkbootstrap GUI and controller logic
|-- datapath.py          # Visual datapath canvas and animations
|-- simulator.py         # Program execution orchestration
|-- processor.py         # Processor model
|-- decoder.py           # Instruction parser and binary encoder
|-- control_unit.py      # Control signal generation
|-- alu.py               # ALU implementation
|-- registers.py         # Register file
|-- memory.py            # Data memory
|-- constants.py         # Shared constants, colors, opcodes, and defaults
|-- assets/              # Optional project assets
`-- README.md
```

---

## Quick Start

### Prerequisites

- Python 3.x
- `pip`
- Tkinter support enabled in your Python installation

### Installation

```bash
pip install ttkbootstrap
```

### Run Locally

```bash
python main.py
```

The simulator will open as a desktop GUI application.

---

## Example Program

```asm
ADD R1,R2,R3
SUB R4,R3,R2
LW R5,100(R0)
SW R1,104(R0)
BEQ R1,R4,2
J 0
```

With the default register state:

```text
R0 = 0
R2 = 10
R3 = 20
```

`ADD R1,R2,R3` executes as:

```text
Fetch -> Decode -> Execute -> Memory -> Write Back
R1 = R2 + R3
R1 = 10 + 20
R1 = 30
```

Generated control signals:

```text
RegWrite = 1
MemRead  = 0
MemWrite = 0
ALUSrc   = 0
MemtoReg = 0
Branch   = 0
Jump     = 0
ALUOp    = ADD
```

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + Enter` | Execute program |
| `F10` | Step instruction |
| `Ctrl + R` | Reset simulator |
| `Ctrl + L` | Load sample program |
| `Ctrl + E` | Export execution log |
| `F11` | Open fullscreen datapath |
| `Esc` | Exit fullscreen datapath |

---

## Default Simulator State

### Registers

```text
R0 = 0
R1 = 0
R2 = 10
R3 = 20
All other registers = 0
```

### Data Memory

```text
Memory[100] = 25
Memory[104] = 60
Memory[108] = 80
Memory[112] = 45
```

---

## Why This Project Is Useful

This simulator helps students connect textbook diagrams with actual instruction behavior. It is especially useful for:

- Understanding single-cycle datapath execution
- Learning how control signals change per instruction
- Demonstrating R-type, memory, branch, and jump instructions
- Explaining register file and memory updates visually
- Building confidence before studying pipelining or advanced CPU design

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python |
| GUI Toolkit | Tkinter |
| Styling | ttkbootstrap |
| Visualization | Tkinter Canvas |
| Architecture | MVC-inspired modular design |

---

<div align="center">

**Interactive Processor Datapath Simulator**

*Built for learning, debugging, and demonstrating CPU datapath execution.*

Python | Tkinter | ttkbootstrap | Computer Organization and Architecture

</div>
