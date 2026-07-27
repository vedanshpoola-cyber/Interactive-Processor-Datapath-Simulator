"""
gui.py
======
GUI: the Tkinter/ttkbootstrap "View + Controller" for the Interactive
Processor Datapath Simulator. It owns the Simulator (model), the
Datapath (canvas renderer) and every widget in the four panels
described in the project brief (Left / Center / Right / Bottom), plus
the Control Signals panel and status bar.

The class is intentionally large (it is the composition root of the
application) but each panel is built by its own `_build_*` method to
keep things readable.
"""

import tkinter as tk
from tkinter import simpledialog, filedialog, messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from constants import (
    WINDOW_TITLE, WINDOW_SIZE, SAMPLE_PROGRAM, STAGES, STAGE_DESCRIPTIONS,
    STAGE_ACTIVE_COMPONENTS, CONTROL_SIGNAL_NAMES, NUM_REGISTERS,
    DEFAULT_STAGE_DELAY_MS, MIN_STAGE_DELAY_MS, MAX_STAGE_DELAY_MS,
)
from datapath import Datapath
from simulator import Simulator
from decoder import DecodeError

LIGHT_THEME = "flatly"
DARK_THEME = "darkly"


class ToolTip:
    """Minimal hover tooltip for any Tk/ttk widget."""

    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event=None):
        if self.tip_window or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            tw, text=self.text, justify="left",
            background="#333333", foreground="#ffffff",
            relief="solid", borderwidth=1, font=("Segoe UI", 9),
            padx=6, pady=3,
        )
        label.pack()

    def _hide(self, _event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


class SimulatorGUI:
    """Top-level application window and controller logic."""

    def __init__(self):
        self.style = tb.Style(theme=LIGHT_THEME)
        self.root = self.style.master
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(1150, 760)

        self.sim = Simulator()
        self.dark_mode = tk.BooleanVar(value=False)
        self.anim_delay_ms = tk.IntVar(value=DEFAULT_STAGE_DELAY_MS)
        self.is_running = False   # guards against overlapping animations
        self.fullscreen_window = None
        self.fullscreen_canvas = None
        self.fullscreen_datapath = None
        self._active_components = ()
        self._last_datapath_event = None
        self._last_datapath_result = None

        self._build_menu_and_shortcuts()
        self._build_layout()
        self._refresh_register_view()
        self._refresh_memory_view()
        self._set_status("Ready. Load or type a program, then Execute or Step.")

    # ==================================================================
    # Layout construction
    # ==================================================================
    def _build_layout(self):
        outer = tb.Frame(self.root)
        outer.pack(fill=BOTH, expand=YES)

        # Top: title bar
        title_bar = tb.Frame(outer, padding=(12, 8))
        title_bar.pack(fill=X, side=TOP)
        tb.Label(
            title_bar, text="Interactive Processor Datapath Simulator",
            font=("Segoe UI", 16, "bold")
        ).pack(side=LEFT)
        theme_switch = tb.Checkbutton(
            title_bar, text="Dark Mode", variable=self.dark_mode,
            bootstyle="round-toggle", command=self._toggle_theme
        )
        theme_switch.pack(side=RIGHT, padx=6)
        ToolTip(theme_switch, "Toggle between Light and Dark themes")

        # Main body: left | center | right, using a horizontal PanedWindow
        body = tb.Panedwindow(outer, orient=HORIZONTAL)
        body.pack(fill=BOTH, expand=YES, padx=8, pady=(0, 4))

        left = tb.Frame(body, padding=8)
        center = tb.Frame(body, padding=8)
        right = tb.Frame(body, padding=8)
        body.add(left, weight=2)
        body.add(center, weight=5)
        body.add(right, weight=2)

        self._build_left_panel(left)
        self._build_center_panel(center)
        self._build_right_panel(right)

        # Bottom panel (log / decode / stats) below everything
        bottom = tb.Frame(outer, padding=8)
        bottom.pack(fill=BOTH, side=BOTTOM)
        self._build_bottom_panel(bottom)

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        status_bar = tb.Label(
            outer, textvariable=self.status_var, anchor="w",
            padding=(10, 4), bootstyle="secondary"
        )
        status_bar.pack(fill=X, side=BOTTOM)

    # ------------------------------------------------------------------
    def _build_left_panel(self, parent):
        tb.Label(parent, text="Program Input", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        self.instr_text = tk.Text(parent, height=14, width=32, wrap="none",
                                   font=("Consolas", 10))
        self.instr_text.pack(fill=BOTH, expand=YES, pady=(4, 8))
        self.instr_text.insert("1.0", "\n".join(SAMPLE_PROGRAM[:3]))
        ToolTip(self.instr_text, "Type one instruction per line, e.g. ADD R1,R2,R3")

        btn_frame = tb.Frame(parent)
        btn_frame.pack(fill=X, pady=4)

        self.btn_execute = tb.Button(
            btn_frame, text="▶ Execute", bootstyle="success",
            command=self.on_execute
        )
        self.btn_execute.grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ToolTip(self.btn_execute, "Run the whole program automatically (Ctrl+Enter)")

        self.btn_step = tb.Button(
            btn_frame, text="⏭ Step", bootstyle="info",
            command=self.on_step
        )
        self.btn_step.grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        ToolTip(self.btn_step, "Execute a single instruction, one stage at a time (F10)")

        self.btn_reset = tb.Button(
            btn_frame, text="⟲ Reset", bootstyle="danger",
            command=self.on_reset
        )
        self.btn_reset.grid(row=1, column=0, sticky="ew", padx=2, pady=2)
        ToolTip(self.btn_reset, "Reset processor, registers and memory (Ctrl+R)")

        self.btn_sample = tb.Button(
            btn_frame, text="⇩ Sample Program", bootstyle="secondary",
            command=self.on_load_sample
        )
        self.btn_sample.grid(row=1, column=1, sticky="ew", padx=2, pady=2)
        ToolTip(self.btn_sample, "Load the built-in demonstration program")

        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)

        tb.Separator(parent).pack(fill=X, pady=8)

        tb.Label(parent, text="Animation Speed", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        speed_row = tb.Frame(parent)
        speed_row.pack(fill=X, pady=(2, 8))
        self.speed_value_lbl = tb.Label(speed_row, text=f"{DEFAULT_STAGE_DELAY_MS} ms/stage")
        self.speed_scale = tb.Scale(
            speed_row, from_=MIN_STAGE_DELAY_MS, to=MAX_STAGE_DELAY_MS,
            orient=HORIZONTAL, variable=self.anim_delay_ms,
            command=lambda v: self.speed_value_lbl.config(text=f"{int(float(v))} ms/stage")
        )
        self.speed_scale.set(DEFAULT_STAGE_DELAY_MS)
        self.speed_scale.pack(fill=X)
        self.speed_value_lbl.pack(anchor="e")
        ToolTip(self.speed_scale, "Delay between pipeline stage animations")

        tb.Separator(parent).pack(fill=X, pady=8)
        tb.Label(parent, text="Supported Instructions", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        supported = "ADD SUB AND OR XOR SLT | LW SW | BEQ BNE | J"
        tb.Label(parent, text=supported, wraplength=230, bootstyle="secondary").pack(anchor="w", pady=(2, 0))

    # ------------------------------------------------------------------
    def _build_center_panel(self, parent):
        header = tb.Frame(parent)
        header.pack(fill=X)
        tb.Label(header, text="Datapath Visualization", font=("Segoe UI", 12, "bold")).pack(side=LEFT)
        self.btn_fullscreen = tb.Button(
            header, text="⛶ Fullscreen", bootstyle="secondary-outline",
            command=self.open_fullscreen_datapath,
        )
        self.btn_fullscreen.pack(side=RIGHT)
        ToolTip(self.btn_fullscreen, "Open a live fullscreen datapath view (F11)")

        canvas_frame = tb.Frame(parent)
        canvas_frame.pack(fill=BOTH, expand=YES, pady=(4, 8))

        h_scroll = tb.Scrollbar(canvas_frame, orient=HORIZONTAL)
        v_scroll = tb.Scrollbar(canvas_frame, orient=VERTICAL)
        self.canvas = tk.Canvas(
            canvas_frame, bg="#1e2124", highlightthickness=0,
            xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set,
        )
        h_scroll.config(command=self.canvas.xview)
        v_scroll.config(command=self.canvas.yview)
        h_scroll.pack(side=BOTTOM, fill=X)
        v_scroll.pack(side=RIGHT, fill=Y)
        self.canvas.pack(side=LEFT, fill=BOTH, expand=YES)

        self.datapath = Datapath(self.canvas)

        # Control signals are presented as live, colour-coded badges so their
        # effect is readable at a glance during a presentation.
        cs_frame = tk.Frame(parent, bg="#0f172a", highlightthickness=1,
                            highlightbackground="#334155", padx=12, pady=10)
        cs_frame.pack(fill=X, pady=(4, 0))
        tk.Label(cs_frame, text="CONTROL SIGNALS", bg="#0f172a", fg="#94a3b8",
                 font=("Segoe UI", 9, "bold")).grid(row=0, column=0, columnspan=4,
                                                       sticky="w", pady=(0, 7))

        self.control_signal_vars = {}
        self.control_signal_badges = {}
        self._control_signal_values = {}
        signal_colors = {
            "RegWrite": "#22c55e", "MemRead": "#3b82f6", "MemWrite": "#f59e0b",
            "ALUSrc": "#06b6d4", "MemtoReg": "#ec4899", "Branch": "#8b5cf6",
            "Jump": "#eab308", "ALUOp": "#3b82f6",
        }
        for i, name in enumerate(CONTROL_SIGNAL_NAMES + ("ALUOp",)):
            col = i % 4
            row = i // 4 + 1
            box = tk.Frame(cs_frame, bg="#1e293b", padx=8, pady=5)
            box.grid(row=row, column=col, sticky="ew", padx=4, pady=3)
            var = tk.StringVar(value="0" if name != "ALUOp" else "NONE")
            self.control_signal_vars[name] = var
            self._control_signal_values[name] = var.get()
            tk.Label(box, text=name, width=10, anchor="w", bg="#1e293b", fg="#cbd5e1",
                     font=("Segoe UI", 9, "bold")).pack(side=LEFT)
            val_lbl = tk.Label(box, textvariable=var, width=7, anchor="center", bg="#475569",
                               fg="#f8fafc", font=("Consolas", 9, "bold"), padx=4, pady=2)
            val_lbl.pack(side=LEFT)
            self.control_signal_vars[f"_{name}_label"] = val_lbl
            self.control_signal_badges[name] = (val_lbl, signal_colors[name])
        for col in range(4):
            cs_frame.grid_columnconfigure(col, weight=1)

    # ------------------------------------------------------------------
    def _build_right_panel(self, parent):
        notebook = tb.Notebook(parent)
        notebook.pack(fill=BOTH, expand=YES)

        # ---- Registers tab ----
        reg_tab = tb.Frame(notebook, padding=6)
        notebook.add(reg_tab, text="Registers")

        tb.Label(reg_tab, text="Double-click a value to edit it.",
                 bootstyle="secondary").pack(anchor="w", pady=(0, 4))

        reg_container = tb.Frame(reg_tab)
        reg_container.pack(fill=BOTH, expand=YES)
        reg_scroll = tb.Scrollbar(reg_container, orient=VERTICAL)
        self.reg_tree = tb.Treeview(
            reg_container, columns=("value",), show="tree headings",
            height=20, yscrollcommand=reg_scroll.set,
        )
        self.reg_tree.heading("#0", text="Register")
        self.reg_tree.heading("value", text="Value")
        self.reg_tree.column("#0", width=90, anchor="w")
        self.reg_tree.column("value", width=90, anchor="center")
        reg_scroll.config(command=self.reg_tree.yview)
        reg_scroll.pack(side=RIGHT, fill=Y)
        self.reg_tree.pack(side=LEFT, fill=BOTH, expand=YES)
        for i in range(NUM_REGISTERS):
            self.reg_tree.insert("", "end", iid=f"R{i}", text=f"R{i}", values=(0,))
        self.reg_tree.tag_configure("active_read", background="#dbeafe", foreground="#0f172a")
        self.reg_tree.tag_configure("active_write", background="#dcfce7", foreground="#14532d")
        self.reg_tree.bind("<Double-1>", self._edit_register)
        ToolTip(self.reg_tree, "Double-click any value to manually edit that register")

        # ---- Memory tab ----
        mem_tab = tb.Frame(notebook, padding=6)
        notebook.add(mem_tab, text="Data Memory")

        tb.Label(mem_tab, text="Double-click a value to edit it.",
                 bootstyle="secondary").pack(anchor="w", pady=(0, 4))

        mem_container = tb.Frame(mem_tab)
        mem_container.pack(fill=BOTH, expand=YES)
        mem_scroll = tb.Scrollbar(mem_container, orient=VERTICAL)
        self.mem_tree = tb.Treeview(
            mem_container, columns=("value",), show="tree headings",
            height=16, yscrollcommand=mem_scroll.set,
        )
        self.mem_tree.heading("#0", text="Address")
        self.mem_tree.heading("value", text="Value")
        self.mem_tree.column("#0", width=90, anchor="w")
        self.mem_tree.column("value", width=90, anchor="center")
        mem_scroll.config(command=self.mem_tree.yview)
        mem_scroll.pack(side=RIGHT, fill=Y)
        self.mem_tree.pack(side=LEFT, fill=BOTH, expand=YES)
        self.mem_tree.tag_configure("active_read", background="#dbeafe", foreground="#0f172a")
        self.mem_tree.tag_configure("active_write", background="#fef3c7", foreground="#78350f")
        self.mem_tree.bind("<Double-1>", self._edit_memory)
        ToolTip(self.mem_tree, "Double-click any value to manually edit that memory word")

        add_row = tb.Frame(mem_tab)
        add_row.pack(fill=X, pady=(6, 0))
        self.new_mem_addr = tk.StringVar()
        self.new_mem_val = tk.StringVar()
        tb.Entry(add_row, textvariable=self.new_mem_addr, width=8).pack(side=LEFT, padx=2)
        tb.Entry(add_row, textvariable=self.new_mem_val, width=8).pack(side=LEFT, padx=2)
        add_btn = tb.Button(add_row, text="+ Add", bootstyle="success-outline",
                             command=self._add_memory_row)
        add_btn.pack(side=LEFT, padx=2)
        ToolTip(add_btn, "Add a new (address, value) pair to Data Memory")

        # ---- Statistics tab ----
        stats_tab = tb.Frame(notebook, padding=10)
        notebook.add(stats_tab, text="Statistics")
        self.stats_vars = {}
        stats_labels = [
            ("Instructions Executed", "instr_count"),
            ("ALU Operations", "alu_count"),
            ("Memory Reads", "mem_reads"),
            ("Memory Writes", "mem_writes"),
            ("Clock Cycle", "clock_cycle"),
            ("Pipeline Stage", "pipeline_stage"),
        ]
        for i, (label, key) in enumerate(stats_labels):
            row = tb.Frame(stats_tab)
            row.pack(fill=X, pady=4)
            tb.Label(row, text=label + ":", width=22, anchor="w",
                     font=("Segoe UI", 10, "bold")).pack(side=LEFT)
            var = tk.StringVar(value="0")
            self.stats_vars[key] = var
            tb.Label(row, textvariable=var, bootstyle="info").pack(side=LEFT)

    # ------------------------------------------------------------------
    def _build_bottom_panel(self, parent):
        notebook = tb.Notebook(parent)
        notebook.pack(fill=BOTH, expand=YES)
        notebook.configure(height=220)

        # ---- Execution log ----
        log_tab = tb.Frame(notebook, padding=6)
        notebook.add(log_tab, text="Execution Log")

        log_container = tb.Frame(log_tab)
        log_container.pack(fill=BOTH, expand=YES)
        log_scroll = tb.Scrollbar(log_container, orient=VERTICAL)
        self.log_text = tk.Text(log_container, height=9, wrap="word",
                                 font=("Consolas", 9), state="disabled",
                                 yscrollcommand=log_scroll.set)
        log_scroll.config(command=self.log_text.yview)
        log_scroll.pack(side=RIGHT, fill=Y)
        self.log_text.pack(side=LEFT, fill=BOTH, expand=YES)

        export_btn = tb.Button(log_tab, text="Export Log to TXT", bootstyle="secondary-outline",
                                command=self.on_export_log)
        export_btn.pack(anchor="e", pady=(4, 0))
        ToolTip(export_btn, "Save the full execution history as a .txt file")

        # ---- Instruction decode ----
        decode_tab = tb.Frame(notebook, padding=10)
        notebook.add(decode_tab, text="Instruction Decode")

        self.decode_vars = {}
        fields = ["Instruction", "Opcode", "Instruction Type", "Binary Representation",
                  "Current Clock Cycle", "Current Pipeline Stage"]
        for i, field_name in enumerate(fields):
            row = tb.Frame(decode_tab)
            row.grid(row=i // 2, column=i % 2, sticky="w", padx=16, pady=6)
            tb.Label(row, text=field_name + ":", width=20, anchor="w",
                     font=("Segoe UI", 10, "bold")).pack(side=LEFT)
            var = tk.StringVar(value="-")
            self.decode_vars[field_name] = var
            tb.Label(row, textvariable=var, bootstyle="primary",
                     font=("Consolas", 10)).pack(side=LEFT)

    # ==================================================================
    # Menu / shortcuts
    # ==================================================================
    def _build_menu_and_shortcuts(self):
        self.root.bind("<Control-Return>", lambda e: self.on_execute())
        self.root.bind("<F10>", lambda e: self.on_step())
        self.root.bind("<Control-r>", lambda e: self.on_reset())
        self.root.bind("<Control-l>", lambda e: self.on_load_sample())
        self.root.bind("<Control-e>", lambda e: self.on_export_log())
        self.root.bind("<F11>", lambda e: self.open_fullscreen_datapath())

    # ==================================================================
    # Actions
    # ==================================================================
    def on_load_sample(self):
        self.instr_text.delete("1.0", "end")
        self.instr_text.insert("1.0", "\n".join(SAMPLE_PROGRAM))
        self._set_status("Sample program loaded.")

    def on_reset(self):
        if self.is_running:
            return
        self.sim.reset()
        self._active_components = ()
        self._last_datapath_event = None
        self._last_datapath_result = None
        self._reset_datapath_highlights()
        self._refresh_register_view()
        self._refresh_memory_view()
        self._refresh_stats()
        self._clear_log()
        self._reset_control_signal_badges()
        for var in self.decode_vars.values():
            var.set("-")
        self._set_status("Processor reset. Registers and memory restored to defaults.")

    def on_execute(self):
        if self.is_running:
            return
        lines = self._current_program_lines()
        if not lines:
            messagebox.showwarning("No Program", "Please enter at least one instruction.")
            return
        self.sim.load_program(lines)
        self._active_components = ()
        self._last_datapath_event = None
        self._last_datapath_result = None
        self._reset_datapath_highlights()
        self._reset_control_signal_badges()
        self._refresh_register_view()
        self._refresh_memory_view()
        self._clear_log()
        self._set_status("Running full program...")
        self._set_buttons_enabled(False)
        self._run_next_instruction(auto_continue=True)

    def on_step(self):
        if self.is_running:
            return
        lines = self._current_program_lines()
        if not lines:
            messagebox.showwarning("No Program", "Please enter at least one instruction.")
            return
        # (Re)load the program only if it changed or nothing is loaded yet.
        if lines != self.sim.program:
            self.sim.load_program(lines)
            self._active_components = ()
            self._last_datapath_event = None
            self._last_datapath_result = None
            self._reset_datapath_highlights()
            self._reset_control_signal_badges()
            self._refresh_register_view()
            self._refresh_memory_view()
            self._clear_log()
        if not self.sim.has_next():
            self._set_status("Program finished. Press Reset to run again.")
            return
        self._set_buttons_enabled(False)
        self._run_next_instruction(auto_continue=False)

    def _current_program_lines(self):
        raw = self.instr_text.get("1.0", "end")
        return [ln for ln in raw.splitlines() if ln.strip()]

    # ------------------------------------------------------------------
    def _run_next_instruction(self, auto_continue: bool):
        """Execute the next instruction in the loaded program, then play its
        stage events back one-by-one via `after()`, and (if auto_continue)
        chain into the following instruction until the program finishes."""
        if not self.sim.has_next():
            self.is_running = False
            self._set_buttons_enabled(True)
            self._set_status("Execution finished.")
            self._refresh_stats()
            return

        instr_index = self.sim.current_index
        instr_text = self.sim.program[instr_index]

        try:
            preview = self.sim.processor.decode_only(instr_text)
            self.decode_vars["Instruction"].set(preview.raw_text)
            self.decode_vars["Opcode"].set(preview.opcode)
            self.decode_vars["Instruction Type"].set(preview.itype)
            self.decode_vars["Binary Representation"].set(preview.binary)
        except DecodeError as exc:
            self._append_log(f"[Error] {exc}\n")

        result = self.sim.step()
        self.is_running = True
        self._play_stage_events(result, instr_index, auto_continue)

    def _play_stage_events(self, result, instr_index, auto_continue, ev_idx=0):
        if result is None or result.error is not None:
            if result is not None:
                self._append_log(f"[Error] {result.error}\n")
            self.is_running = False
            self._set_buttons_enabled(True)
            if auto_continue:
                self._run_next_instruction(True)
            return

        if ev_idx >= len(result.stage_events):
            # Instruction fully executed: refresh side panels.
            self._refresh_register_view()
            self._refresh_memory_view()
            self._refresh_stats()
            self._update_control_signals(result.control_signals.as_dict())
            self.is_running = False
            if auto_continue:
                self.root.after(int(self.anim_delay_ms.get()), lambda: self._run_next_instruction(True))
            else:
                self._set_buttons_enabled(True)
                self._set_status(f"Executed instruction {instr_index}: {result.instruction.raw_text}")
            return

        event = result.stage_events[ev_idx]
        self.decode_vars["Current Pipeline Stage"].set(event.stage)
        self.decode_vars["Current Clock Cycle"].set(str(self.sim.processor.clock_cycle))
        self._append_log(f"[{result.instruction.raw_text}] {event.stage}: {event.message}\n")
        self._active_components = tuple(event.active_components)
        self._update_datapath_execution(event, result)
        if event.stage == "DECODE":
            self._update_control_signals(result.control_signals.as_dict())
        self._highlight_data_views(event.stage, result)

        self.root.after(
            int(self.anim_delay_ms.get()),
            lambda: self._play_stage_events(result, instr_index, auto_continue, ev_idx + 1)
        )

    # ------------------------------------------------------------------
    def on_export_log(self):
        if not self.sim.history:
            messagebox.showinfo("Nothing to Export", "Run or step through a program first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile="execution_log.txt",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.sim.export_log_text())
        self._set_status(f"Execution log exported to {path}")

    # ==================================================================
    # Register / Memory editing
    # ==================================================================
    def _edit_register(self, _event):
        item = self.reg_tree.focus()
        if not item:
            return
        reg_index = int(item[1:])
        current = self.sim.processor.register_file.read(reg_index)
        new_val = simpledialog.askinteger(
            "Edit Register", f"New value for R{reg_index}:", initialvalue=current
        )
        if new_val is not None:
            self.sim.processor.register_file.write(reg_index, new_val)
            self._refresh_register_view()
            self._set_status(f"R{reg_index} manually set to {new_val}")

    def _edit_memory(self, _event):
        item = self.mem_tree.focus()
        if not item:
            return
        address = int(item[len("MEM"):])
        current = self.sim.processor.memory.read(address)
        new_val = simpledialog.askinteger(
            "Edit Memory", f"New value for Memory[{address}]:", initialvalue=current
        )
        if new_val is not None:
            self.sim.processor.memory.write(address, new_val)
            self._refresh_memory_view()
            self._set_status(f"Memory[{address}] manually set to {new_val}")

    def _add_memory_row(self):
        try:
            addr = int(self.new_mem_addr.get())
            val = int(self.new_mem_val.get())
        except ValueError:
            messagebox.showwarning("Invalid Input", "Address and value must be integers.")
            return
        self.sim.processor.memory.write(addr, val)
        self.new_mem_addr.set("")
        self.new_mem_val.set("")
        self._refresh_memory_view()

    # ==================================================================
    # View refresh helpers
    # ==================================================================
    def _refresh_register_view(self):
        regs = self.sim.processor.register_file.all_registers()
        for i in range(NUM_REGISTERS):
            self.reg_tree.item(f"R{i}", values=(regs[i],))

    def _refresh_memory_view(self):
        for row in self.mem_tree.get_children():
            self.mem_tree.delete(row)
        for addr, val in self.sim.processor.memory.all_addresses().items():
            self.mem_tree.insert("", "end", iid=f"MEM{addr}", text=str(addr), values=(val,))

    def _refresh_stats(self):
        p = self.sim.processor
        self.stats_vars["instr_count"].set(str(p.instruction_count))
        self.stats_vars["alu_count"].set(str(p.alu_op_count))
        self.stats_vars["mem_reads"].set(str(p.mem_read_count))
        self.stats_vars["mem_writes"].set(str(p.mem_write_count))
        self.stats_vars["clock_cycle"].set(str(p.clock_cycle))
        self.stats_vars["pipeline_stage"].set(self.decode_vars["Current Pipeline Stage"].get())

    def _update_control_signals(self, signals: dict):
        for name, value in signals.items():
            if name in self.control_signal_vars:
                text_value = str(value)
                previous = self._control_signal_values.get(name)
                self.control_signal_vars[name].set(text_value)
                self._control_signal_values[name] = text_value
                badge, active_color = self.control_signal_badges[name]
                active = (value == 1) or (name == "ALUOp" and value != "NONE")
                target_color = active_color if active else "#475569"
                if previous != text_value:
                    # A short flash makes signal changes visible without
                    # interrupting the execution animation.
                    badge.configure(bg="#e2e8f0", fg="#0f172a")
                    self.root.after(120, lambda b=badge, c=target_color: b.configure(bg=c, fg="#f8fafc"))
                else:
                    badge.configure(bg=target_color, fg="#f8fafc")

    def _reset_control_signal_badges(self):
        for name, var in self.control_signal_vars.items():
            if name.startswith("_"):
                continue
            var.set("0" if name != "ALUOp" else "NONE")
            self._control_signal_values[name] = var.get()
            badge, _color = self.control_signal_badges[name]
            badge.configure(bg="#475569", fg="#f8fafc")

    def _highlight_data_views(self, stage, result):
        """Focus the supporting register/memory table on the active data."""
        if stage == "WRITEBACK":
            self._refresh_register_view()
        elif stage == "MEMORY":
            self._refresh_memory_view()
        for item in self.reg_tree.get_children():
            self.reg_tree.item(item, tags=())
        for item in self.mem_tree.get_children():
            self.mem_tree.item(item, tags=())

        instruction = result.instruction
        if stage == "DECODE":
            source_ids = [f"R{index}" for index in (instruction.rs, instruction.rt) if index is not None]
            for item in source_ids:
                self.reg_tree.item(item, tags=("active_read",))
            if source_ids:
                self.reg_tree.selection_set(source_ids)
                self.reg_tree.see(source_ids[0])
        elif stage == "WRITEBACK" and result.register_writes:
            item = f"R{next(iter(result.register_writes))}"
            self.reg_tree.item(item, tags=("active_write",))
            self.reg_tree.selection_set(item)
            self.reg_tree.see(item)
        elif stage == "MEMORY" and result.alu_result is not None:
            item = f"MEM{result.alu_result}"
            if self.mem_tree.exists(item):
                tag = "active_write" if instruction.opcode == "SW" else "active_read"
                self.mem_tree.item(item, tags=(tag,))
                self.mem_tree.selection_set(item)
                self.mem_tree.see(item)

    def _append_log(self, text: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _set_status(self, text: str):
        self.status_var.set(text)

    def _set_buttons_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.btn_execute.configure(state=state)
        self.btn_step.configure(state=state)
        self.btn_sample.configure(state=state)

    # ==================================================================
    # Fullscreen datapath view
    # ==================================================================
    def open_fullscreen_datapath(self):
        """Show a live, full-window copy of the datapath canvas.

        A separate canvas is used so the main dashboard remains intact.  Every
        stage highlight and wire pulse is sent to both canvases while this view
        is open.
        """
        if self.fullscreen_window and self.fullscreen_window.winfo_exists():
            self.fullscreen_window.lift()
            self.fullscreen_window.focus_force()
            return

        window = tk.Toplevel(self.root)
        self.fullscreen_window = window
        window.title("Datapath Visualization — Fullscreen")
        window.configure(background="#1e2124")
        window.attributes("-fullscreen", True)
        window.protocol("WM_DELETE_WINDOW", self.close_fullscreen_datapath)
        window.bind("<Escape>", lambda _event: self.close_fullscreen_datapath())
        window.bind("<F11>", lambda _event: self.close_fullscreen_datapath())

        header = tb.Frame(window, padding=(14, 8))
        header.pack(fill=X)
        tb.Label(header, text="Datapath Visualization", font=("Segoe UI", 15, "bold")).pack(side=LEFT)
        tb.Label(header, text="Live execution view  •  Press Esc to return", bootstyle="secondary").pack(side=LEFT, padx=14)
        tb.Button(header, text="Exit Fullscreen (Esc)", bootstyle="secondary-outline",
                  command=self.close_fullscreen_datapath).pack(side=RIGHT)

        canvas_frame = tb.Frame(window, padding=(12, 0, 12, 12))
        canvas_frame.pack(fill=BOTH, expand=YES)
        h_scroll = tb.Scrollbar(canvas_frame, orient=HORIZONTAL)
        v_scroll = tb.Scrollbar(canvas_frame, orient=VERTICAL)
        canvas = tk.Canvas(
            canvas_frame,
            bg="#1e2124" if self.dark_mode.get() else "#f4f6f7",
            highlightthickness=0,
            xscrollcommand=h_scroll.set,
            yscrollcommand=v_scroll.set,
        )
        h_scroll.config(command=canvas.xview)
        v_scroll.config(command=canvas.yview)
        h_scroll.pack(side=BOTTOM, fill=X)
        v_scroll.pack(side=RIGHT, fill=Y)
        canvas.pack(side=LEFT, fill=BOTH, expand=YES)

        self.fullscreen_canvas = canvas
        self.fullscreen_datapath = Datapath(canvas)
        if self._last_datapath_event is not None:
            self.fullscreen_datapath.update_execution(
                self._last_datapath_event.stage,
                self._last_datapath_result.instruction,
                self._last_datapath_result,
                self._last_datapath_event,
            )
        else:
            self._highlight_datapaths(self._active_components)
        window.focus_force()

    def close_fullscreen_datapath(self):
        """Close only the auxiliary visualisation window."""
        window = self.fullscreen_window
        self.fullscreen_window = None
        self.fullscreen_canvas = None
        self.fullscreen_datapath = None
        if window and window.winfo_exists():
            window.destroy()

    def _all_datapaths(self):
        """Return the main renderer plus the live fullscreen renderer, if any."""
        renderers = [self.datapath]
        if self.fullscreen_datapath is not None:
            renderers.append(self.fullscreen_datapath)
        return renderers

    def _reset_datapath_highlights(self):
        for datapath in self._all_datapaths():
            datapath.reset_highlight()

    def _highlight_datapaths(self, components):
        for datapath in self._all_datapaths():
            datapath.highlight_components(components)

    def _pulse_datapath_wire(self, src, dst):
        for datapath in self._all_datapaths():
            datapath.pulse_wire(src, dst)

    def _update_datapath_execution(self, event, result):
        """Send a stage event to every visible datapath workflow renderer."""
        self._last_datapath_event = event
        self._last_datapath_result = result
        for datapath in self._all_datapaths():
            datapath.update_execution(event.stage, result.instruction, result, event)

    # ==================================================================
    # Theme
    # ==================================================================
    def _toggle_theme(self):
        theme = DARK_THEME if self.dark_mode.get() else LIGHT_THEME
        self.style.theme_use(theme)
        # The workflow canvas intentionally keeps its slate presentation
        # palette in both application themes for readable active-flow contrast.

    # ==================================================================
    def run(self):
        self.root.mainloop()
