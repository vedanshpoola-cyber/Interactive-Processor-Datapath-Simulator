"""Animated, presentation-oriented processor datapath workflow view."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Tuple


# The diagram is intentionally a left-to-right story rather than a literal
# wiring schematic.  It is sized for a 1080p presentation and scrolls on
# smaller screens through the canvas supplied by the GUI.
CANVAS_SIZE = (1880, 780)
CARD_W, CARD_H = 142, 94

COLORS = {
    "background": "#0f172a",
    "card": "#1e293b",
    "card_border": "#334155",
    "text": "#f8fafc",
    "muted": "#94a3b8",
    "line": "#64748b",
    "primary": "#3b82f6",
    "success": "#22c55e",
    "warning": "#f59e0b",
    "glow": "#1d4ed8",
    "shadow": "#0b1220",
    "pulse": "#e0f2fe",
    "pulse_glow": "#2563eb",
}

CARD_INFO = {
    "PC": ("◎", "Program Counter", "Address of next instruction"),
    "INSTR_MEM": ("▣", "Instruction Memory", "Fetch instruction"),
    "DECODE": ("⌁", "Instruction Decode", "Decode opcode & operands"),
    "REG_FILE": ("▤", "Register File", "Read source registers"),
    "CONTROL_UNIT": ("⚙", "Control Unit", "Generate control signals"),
    "CONTROL_SIGNALS": ("≡", "Control Signals", "Route the data path"),
    "MUX_ALUSRC": ("◆", "ALU Source MUX", "Select ALU operand"),
    "ALU": ("Σ", "ALU", "Arithmetic logic unit"),
    "DATA_MEM": ("▤", "Data Memory", "Load / store data"),
    "MUX_MEMTOREG": ("◆", "MemToReg MUX", "Select write-back data"),
    "WRITE_BACK": ("✎", "Write Back", "Commit result"),
    "PC_UPDATE": ("↺", "Next Instruction", "Update program counter"),
}

# x, y positions use an 8px rhythm and leave a clear split/merge branch.
POSITIONS = {
    "PC": (34, 300), "INSTR_MEM": (216, 300), "DECODE": (398, 300),
    "REG_FILE": (590, 178), "CONTROL_UNIT": (590, 410),
    "CONTROL_SIGNALS": (772, 500), "MUX_ALUSRC": (772, 300),
    "ALU": (954, 300), "DATA_MEM": (1136, 300),
    "MUX_MEMTOREG": (1318, 300), "WRITE_BACK": (1500, 300),
    "PC_UPDATE": (1682, 300),
}

STAGES = ("FETCH", "DECODE", "EXECUTE", "MEMORY", "WRITEBACK")
STAGE_LABELS = {
    "FETCH": "Fetch", "DECODE": "Decode", "EXECUTE": "Execute",
    "MEMORY": "Memory", "WRITEBACK": "Write Back",
}
STAGE_ACTIVE_CARD = {
    "FETCH": "INSTR_MEM", "DECODE": "DECODE", "EXECUTE": "ALU",
    "MEMORY": "DATA_MEM", "WRITEBACK": "WRITE_BACK",
}


class Datapath:
    """Render and animate a high-level execution workflow on a Tk canvas.

    The class stays deliberately model-free.  ``update_execution`` accepts the
    already-computed execution result from the GUI and uses it only for labels,
    routing and animation.  This preserves all processor functionality.
    """

    def __init__(self, canvas):
        self.canvas = canvas
        self.cards: Dict[str, Dict[str, int]] = {}
        self.card_tags: Dict[str, str] = {}
        self.card_centers: Dict[str, Tuple[float, float]] = {}
        self.progress_items: Dict[str, Tuple[int, int]] = {}
        self._active_card = None
        self._active_scale = 1.0
        self._card_animation = None
        self._pulse_jobs: List[str] = []
        self._pulse_items: List[int] = []
        self._current_stage = None
        self._instruction_items: Dict[str, int] = {}
        self._alu_items: Dict[str, int] = {}
        self.draw_static_diagram()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw_static_diagram(self) -> None:
        self.canvas.delete("all")
        self.canvas.configure(background=COLORS["background"], scrollregion=(0, 0, *CANVAS_SIZE))
        self._draw_title_area()
        self._draw_connections()
        for name, (x, y) in POSITIONS.items():
            self._draw_card(name, x, y)
        self._draw_detail_panels()

    def _draw_title_area(self) -> None:
        self.canvas.create_text(34, 28, anchor="w", text="INSTRUCTION PROGRESS",
                                fill=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        x = 34
        for index, stage in enumerate(STAGES):
            width = 150 if stage != "WRITEBACK" else 165
            rect = self._rounded_rect(x, 44, x + width, 80, 18,
                                      fill="#334155", outline="#475569", width=1,
                                      tags=("progress", stage))
            text = self.canvas.create_text(x + width / 2, 62, text=STAGE_LABELS[stage],
                                           fill=COLORS["muted"], font=("Segoe UI", 10, "bold"))
            self.progress_items[stage] = (rect, text)
            if index < len(STAGES) - 1:
                self.canvas.create_line(x + width + 8, 62, x + width + 26, 62,
                                        fill=COLORS["line"], width=2, arrow="last")
            x += width + 34

        self.canvas.create_text(34, 116, anchor="w", text="LIVE DATAPATH WORKFLOW",
                                fill=COLORS["text"], font=("Segoe UI", 18, "bold"))
        self.canvas.create_text(34, 143, anchor="w",
                                text="Follow the active card and the moving pulse through each processor stage.",
                                fill=COLORS["muted"], font=("Segoe UI", 10))

        self.canvas.create_text(1220, 28, anchor="w", text="CURRENT INSTRUCTION",
                                fill=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        self._instruction_items["instruction"] = self.canvas.create_text(
            1220, 57, anchor="w", text="Waiting for an instruction", fill=COLORS["text"],
            font=("Consolas", 14, "bold"))
        self._instruction_items["fields"] = self.canvas.create_text(
            1220, 79, anchor="w", text="Opcode —   Sources —   Destination —", fill=COLORS["muted"],
            font=("Consolas", 9))

    def _draw_connections(self) -> None:
        # Main data route and the two decode branches.
        self._draw_path(["PC", "INSTR_MEM", "DECODE"], "main")
        self._draw_path(["DECODE", "REG_FILE", "MUX_ALUSRC"], "register")
        self._draw_path(["DECODE", "CONTROL_UNIT", "CONTROL_SIGNALS", "MUX_ALUSRC"], "control")
        self._draw_path(["MUX_ALUSRC", "ALU", "DATA_MEM", "MUX_MEMTOREG", "WRITE_BACK", "PC_UPDATE"], "main")
        # Bypass route is used by non-memory instructions.
        self._draw_path(["ALU", "MUX_MEMTOREG"], "bypass", dash=(5, 4))
        # Loop around the workflow back to the PC.
        start = self._right_center("PC_UPDATE")
        end = self._left_center("PC")
        points = [start, (1815, 650), (105, 650), end]
        self._line_from_points(points, tags=("wire", "loop"), dash=(6, 4))
        self.canvas.create_text(960, 670, text="PC update → next instruction", fill=COLORS["muted"],
                                font=("Segoe UI", 9, "italic"))

    def _draw_path(self, names: Iterable[str], kind: str, dash=None) -> None:
        names = list(names)
        for src, dst in zip(names, names[1:]):
            self._line_from_points(self._route_points(src, dst), tags=("wire", f"{src}->{dst}", kind), dash=dash)

    def _line_from_points(self, points, tags, dash=None) -> None:
        flat = [coordinate for point in points for coordinate in point]
        self.canvas.create_line(*flat, fill=COLORS["line"], width=3, arrow="last",
                                arrowshape=(10, 12, 5), joinstyle="round", smooth=True,
                                splinesteps=18, dash=dash, tags=tags)

    def _draw_card(self, name: str, x: int, y: int) -> None:
        tag = f"card:{name}"
        self.card_tags[name] = tag
        shadow = self._rounded_rect(x + 5, y + 7, x + CARD_W + 5, y + CARD_H + 7, 16,
                                    fill=COLORS["shadow"], outline="", tags=(tag, "shadow"))
        rect = self._rounded_rect(x, y, x + CARD_W, y + CARD_H, 16, fill=COLORS["card"],
                                  outline=COLORS["card_border"], width=2, tags=(tag, "card"))
        icon, title, subtitle = CARD_INFO[name]
        icon_item = self.canvas.create_text(x + 20, y + 28, text=icon, fill=COLORS["primary"],
                                            font=("Segoe UI Symbol", 16, "bold"), tags=(tag,))
        title_item = self.canvas.create_text(x + 40, y + 27, anchor="w", text=title,
                                             fill=COLORS["text"], font=("Segoe UI", 10, "bold"), tags=(tag,))
        subtitle_item = self.canvas.create_text(x + 16, y + 66, anchor="w", text=subtitle,
                                                fill=COLORS["muted"], font=("Segoe UI", 8), tags=(tag,))
        self.cards[name] = {"shadow": shadow, "rect": rect, "icon": icon_item,
                            "title": title_item, "subtitle": subtitle_item}
        self.card_centers[name] = (x + CARD_W / 2, y + CARD_H / 2)

    def _draw_detail_panels(self) -> None:
        # The ALU panel makes values visible during Execute without adding more
        # clutter to the workflow itself.
        x, y, w, h = 954, 452, 322, 104
        self._rounded_rect(x, y, x + w, y + h, 16, fill="#172033", outline="#334155", width=1)
        self.canvas.create_text(x + 16, y + 18, anchor="w", text="ALU ACTIVITY",
                                fill=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        self._alu_items["operands"] = self.canvas.create_text(x + 16, y + 47, anchor="w",
            text="Operands  —  and  —", fill=COLORS["text"], font=("Consolas", 10, "bold"))
        self._alu_items["operation"] = self.canvas.create_text(x + 16, y + 76, anchor="w",
            text="Operation  —       Result  —", fill=COLORS["muted"], font=("Consolas", 9))

    # ------------------------------------------------------------------
    # State update API used by gui.py
    # ------------------------------------------------------------------
    def update_execution(self, stage, instruction, result=None, event=None) -> None:
        """Display one execution event and launch its workflow animation."""
        self._current_stage = stage
        self._update_progress(stage)
        self._update_instruction(instruction)
        self._update_alu(instruction, result, event)
        active = STAGE_ACTIVE_CARD.get(stage)
        if stage == "MEMORY" and getattr(instruction, "opcode", "") not in ("LW", "SW"):
            active = "MUX_MEMTOREG"
        if active:
            self._activate_card(active)
        self._animate_stage_flow(stage, instruction)

    def reset_highlight(self) -> None:
        self._cancel_card_animation()
        self._clear_pulses()
        self._restore_active_card()
        self._active_card = None
        self._current_stage = None
        for stage, (rect, text) in self.progress_items.items():
            self.canvas.itemconfig(rect, fill="#334155", outline="#475569")
            self.canvas.itemconfig(text, fill=COLORS["muted"])

    def highlight_components(self, components) -> None:
        """Compatibility hook for callers that only know old component IDs."""
        components = tuple(components)
        if components:
            self._activate_card(components[-1] if components[-1] in self.cards else "ALU")

    def pulse_wire(self, src, dst, steps=36, on_done=None) -> None:
        """Compatibility hook: animate a pulse between legacy component names."""
        route = self._legacy_route(src, dst)
        self._animate_route(route, steps=steps, on_done=on_done)

    # ------------------------------------------------------------------
    # Workflow and card animation
    # ------------------------------------------------------------------
    def _update_progress(self, current_stage: str) -> None:
        try:
            current_index = STAGES.index(current_stage)
        except ValueError:
            return
        for index, stage in enumerate(STAGES):
            rect, text = self.progress_items[stage]
            if index < current_index:
                fill, outline, foreground = "#14532d", COLORS["success"], COLORS["success"]
            elif index == current_index:
                fill, outline, foreground = "#1d4ed8", COLORS["primary"], COLORS["text"]
            else:
                fill, outline, foreground = "#334155", "#475569", COLORS["muted"]
            self.canvas.itemconfig(rect, fill=fill, outline=outline)
            self.canvas.itemconfig(text, fill=foreground)

    def _update_instruction(self, instruction) -> None:
        if instruction is None:
            return
        source1 = f"R{instruction.rs}" if instruction.rs is not None else "—"
        source2 = f"R{instruction.rt}" if instruction.rt is not None else "—"
        destination = f"R{instruction.rd}" if instruction.rd is not None else "—"
        immediate = "—" if instruction.immediate is None else str(instruction.immediate)
        self.canvas.itemconfig(self._instruction_items["instruction"], text=instruction.raw_text)
        self.canvas.itemconfig(self._instruction_items["fields"],
            text=f"Opcode {instruction.opcode}   Source {source1}, {source2}   Destination {destination}   Immediate {immediate}")

    def _update_alu(self, instruction, result, event) -> None:
        if event is None or event.stage != "EXECUTE":
            return
        values = []
        for register in (getattr(instruction, "rs", None), getattr(instruction, "rt", None)):
            if register is not None:
                values.append(f"R{register}")
        operands = " and ".join(values) if values else "immediate operation"
        result_value = getattr(result, "alu_result", None)
        result_text = "—" if result_value is None else str(result_value)
        self.canvas.itemconfig(self._alu_items["operands"], text=f"Operands  {operands}")
        self.canvas.itemconfig(self._alu_items["operation"],
            text=f"Operation  {instruction.opcode:<7} Result  {result_text}")

    def _activate_card(self, name: str) -> None:
        if name not in self.cards:
            return
        self._cancel_card_animation()
        if self._active_card == name:
            return
        self._restore_active_card()
        self._active_card = name
        card = self.cards[name]
        self.canvas.itemconfig(card["rect"], outline=COLORS["primary"], width=3, fill="#223a5e")
        self.canvas.itemconfig(card["shadow"], fill=COLORS["glow"])
        self.canvas.itemconfig(card["icon"], fill="#93c5fd")
        self._animate_card_scale(name, 1.05)

    def _restore_active_card(self) -> None:
        if not self._active_card:
            return
        name = self._active_card
        tag = self.card_tags[name]
        if self._active_scale != 1.0:
            cx, cy = self.card_centers[name]
            self.canvas.scale(tag, cx, cy, 1 / self._active_scale, 1 / self._active_scale)
        card = self.cards[name]
        self.canvas.itemconfig(card["rect"], outline=COLORS["card_border"], width=2, fill=COLORS["card"])
        self.canvas.itemconfig(card["shadow"], fill=COLORS["shadow"])
        self.canvas.itemconfig(card["icon"], fill=COLORS["primary"])
        self._active_scale = 1.0

    def _animate_card_scale(self, name: str, target: float) -> None:
        start = self._active_scale
        frames = 8
        tag = self.card_tags[name]
        cx, cy = self.card_centers[name]

        def tick(frame=1):
            progress = frame / frames
            eased = progress * progress * (3 - 2 * progress)
            scale = start + (target - start) * eased
            factor = scale / self._active_scale
            self.canvas.scale(tag, cx, cy, factor, factor)
            self._active_scale = scale
            if frame < frames:
                self._card_animation = self.canvas.after(16, lambda: tick(frame + 1))
            else:
                self._card_animation = None

        tick()

    def _animate_stage_flow(self, stage: str, instruction) -> None:
        self._clear_pulses()
        opcode = getattr(instruction, "opcode", "")
        routes = {
            "FETCH": [["PC", "INSTR_MEM", "DECODE"]],
            "DECODE": [["DECODE", "REG_FILE"], ["DECODE", "CONTROL_UNIT", "CONTROL_SIGNALS"]],
            "EXECUTE": [["REG_FILE", "MUX_ALUSRC", "ALU"], ["CONTROL_SIGNALS", "MUX_ALUSRC"]],
            "MEMORY": [["ALU", "DATA_MEM", "MUX_MEMTOREG"]] if opcode in ("LW", "SW") else [["ALU", "MUX_MEMTOREG"]],
            "WRITEBACK": [["MUX_MEMTOREG", "WRITE_BACK", "REG_FILE", "PC_UPDATE", "PC"]],
        }.get(stage, [])
        for route in routes:
            self._animate_route(route)

    def _animate_route(self, route: List[str], steps=42, on_done=None) -> None:
        points = self._points_for_route(route)
        if len(points) < 2:
            return
        lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
        total = sum(lengths) or 1
        glow = self.canvas.create_oval(0, 0, 0, 0, fill=COLORS["pulse_glow"], outline="", tags=("pulse",))
        dot = self.canvas.create_oval(0, 0, 0, 0, fill=COLORS["pulse"], outline="", tags=("pulse",))
        self._pulse_items.extend((glow, dot))

        def point_at(distance):
            for index, length in enumerate(lengths):
                if distance <= length or index == len(lengths) - 1:
                    ratio = distance / length if length else 1
                    x1, y1 = points[index]
                    x2, y2 = points[index + 1]
                    return x1 + (x2 - x1) * ratio, y1 + (y2 - y1) * ratio
                distance -= length

        def tick(frame=0):
            linear = frame / steps
            eased = linear * linear * (3 - 2 * linear)
            x, y = point_at(total * eased)
            self.canvas.coords(glow, x - 10, y - 10, x + 10, y + 10)
            self.canvas.coords(dot, x - 4, y - 4, x + 4, y + 4)
            if frame < steps:
                job = self.canvas.after(16, lambda: tick(frame + 1))
                self._pulse_jobs.append(job)
            else:
                self.canvas.delete(glow)
                self.canvas.delete(dot)
                if on_done:
                    on_done()

        tick()

    # ------------------------------------------------------------------
    # Geometry and cleanup helpers
    # ------------------------------------------------------------------
    def _points_for_route(self, route: List[str]):
        points = []
        for src, dst in zip(route, route[1:]):
            segment = self._route_points(src, dst)
            points.extend(segment if not points else segment[1:])
        return points

    def _legacy_route(self, src: str, dst: str) -> List[str]:
        aliases = {
            "SIGN_EXTEND": "CONTROL_SIGNALS", "SHIFT_LEFT": "CONTROL_SIGNALS",
            "ADDER_PC4": "PC_UPDATE", "ADDER_BRANCH": "PC_UPDATE", "MUX_PC": "PC_UPDATE",
        }
        src = aliases.get(src, src)
        dst = aliases.get(dst, dst)
        if src == "INSTR_MEM" and dst == "REG_FILE":
            return ["INSTR_MEM", "DECODE", "REG_FILE"]
        if src == "REG_FILE" and dst == "ALU":
            return ["REG_FILE", "MUX_ALUSRC", "ALU"]
        if src == "WRITE_BACK" and dst == "REG_FILE":
            return ["WRITE_BACK", "REG_FILE"]
        return [name for name in (src, dst) if name in POSITIONS]

    def _route_points(self, src: str, dst: str):
        start = self._right_center(src)
        end = self._left_center(dst)
        sx, sy = start
        ex, ey = end
        if abs(sy - ey) < 12:
            return [start, end]
        middle_x = (sx + ex) / 2
        return [start, (middle_x, sy), (middle_x, ey), end]

    def _left_center(self, name: str):
        x, y = POSITIONS[name]
        return x, y + CARD_H / 2

    def _right_center(self, name: str):
        x, y = POSITIONS[name]
        return x + CARD_W, y + CARD_H / 2

    def _clear_pulses(self) -> None:
        for job in self._pulse_jobs:
            try:
                self.canvas.after_cancel(job)
            except Exception:
                pass
        self._pulse_jobs.clear()
        for item in self._pulse_items:
            self.canvas.delete(item)
        self._pulse_items.clear()

    def _cancel_card_animation(self) -> None:
        if self._card_animation is not None:
            self.canvas.after_cancel(self._card_animation)
            self._card_animation = None

    def _rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
                  x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
                  x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1]
        return self.canvas.create_polygon(points, smooth=True, splinesteps=18, **kwargs)
