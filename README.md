python main.py# Interactive Processor Datapath Simulator and Control Signal Generator

A desktop application (Python + Tkinter/ttkbootstrap) that visually simulates
the execution of simplified CPU instructions on a MIPS-inspired single-cycle
datapath, generating live control signals, register/memory updates, and a
step-by-step execution log. Built for computer organization & architecture
(COA) coursework and final-year engineering demonstrations.

## Features

- **Modern themed UI** (ttkbootstrap) with a Light/Dark mode toggle.
- **Left panel** — instruction editor, Execute / Step / Reset / Load Sample
  Program buttons, and an animation-speed slider.
- **Center panel** — an interactive Canvas datapath diagram (PC, Instruction
  Memory, Control Unit, Register File, ALU, Data Memory, Sign Extend, Shift
  Left, MUXes, Adders, Write Back) with green "glow" highlighting of active
  components and animated pulse dots showing data movement along wires. Its
  **Fullscreen** button opens a live execution view of the entire datapath;
  press `Esc` to return.
- **Presentation workflow view** — the datapath is arranged as a clear
  left-to-right Fetch → Decode → Execute → Memory → Write Back story, with a
  stage progress bar, decode split/merge flow, memory bypass, PC loop-back,
  current-instruction fields, ALU activity, and smooth 60 FPS data pulses.
- **Right panel** — live, editable Register File (R0–R31) and Data Memory
  views (double-click any value to edit it), plus a running statistics tab.
- **Bottom panel** — scrolling execution log, instruction decode view
  (opcode, instruction type, binary encoding, clock cycle, pipeline stage),
  with one-click export of the full log to a `.txt` file.
- **Control Signals panel** — RegWrite, MemRead, MemWrite, ALUSrc,
  MemtoReg, Branch, Jump, and ALUOp, recomputed automatically per
  instruction.
- **Supported instructions:** `ADD SUB AND OR XOR SLT LW SW BEQ BNE J`
- Keyboard shortcuts: `Ctrl+Enter` Execute, `F10` Step, `Ctrl+R` Reset,
  `Ctrl+L` Load Sample, `Ctrl+E` Export Log, `F11` Fullscreen Datapath.
- Tooltips on every major control.

## Instruction syntax

```
ADD Rd,Rs,Rt        # Rd = Rs + Rt
SUB Rd,Rs,Rt        # Rd = Rs - Rt
AND Rd,Rs,Rt
OR  Rd,Rs,Rt
XOR Rd,Rs,Rt
SLT Rd,Rs,Rt        # Rd = (Rs < Rt) ? 1 : 0
LW  Rt,offset(Rs)    # Rt = Memory[Rs + offset]
SW  Rt,offset(Rs)    # Memory[Rs + offset] = Rt
BEQ Rs,Rt,offset     # if Rs == Rt: PC = PC + 1 + offset
BNE Rs,Rt,offset     # if Rs != Rt: PC = PC + 1 + offset
J   target           # PC = target (absolute instruction index)
```

## Getting started

```bash
pip install ttkbootstrap
python main.py
```

## Project structure

```
project/
├── main.py            # Entry point
├── gui.py              # ttkbootstrap View/Controller (all panels & wiring)
├── processor.py         # Processor model: ties ALU/Registers/Memory/Control together
├── alu.py                # ALU unit
├── registers.py          # RegisterFile (R0-R31)
├── memory.py              # Sparse word-addressed Data Memory
├── control_unit.py         # Control signal generation table
├── decoder.py                # Assembly-text -> Instruction parser + binary encoder
├── datapath.py                # Canvas-based datapath diagram + glow/pulse animation
├── simulator.py                # Program loader, step/run-all orchestration, log export
├── constants.py                 # Shared configuration: opcodes, colors, layout, defaults
├── assets/                       # (reserved for icons/images)
└── README.md
```

## Architecture notes (MVC)

- **Model:** `alu.py`, `registers.py`, `memory.py`, `control_unit.py`,
  `decoder.py`, `processor.py`, `simulator.py` — no Tkinter imports, fully
  unit-testable in isolation.
- **View:** `datapath.py` (canvas rendering) and the widget-building parts
  of `gui.py`.
- **Controller:** the action handlers in `gui.py` (`on_execute`, `on_step`,
  `on_reset`, editing callbacks) which translate user interaction into
  Model calls and drive the View's animation.

## Default state

- Registers: `R0=0, R1=0, R2=10, R3=20`, all others `0`.
- Data Memory: `100:25, 104:60, 108:80, 112:45`.

## Example

`ADD R1,R2,R3` with the defaults above executes as:
Fetch → Decode (reads R2=10, R3=20) → Execute (ALU: 10+20=30) → Memory
(skipped) → Writeback (`R1 = 30`), with control signals
`RegWrite=1, MemRead=0, MemWrite=0, ALUSrc=0, MemtoReg=0, Branch=0, Jump=0, ALUOp=ADD`.
