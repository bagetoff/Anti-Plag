import tkinter as tk

from ui_frames import RoundedFrame
from ui_dropdowns import RoundedDropdown
from ui_indicators import ColorPillBadge
from ui_diff_widgets import DarkScrollbar, ToggleSwitch


class DiffViewerPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f8f9fa")
        self.diff_mode_var = tk.StringVar(value="Сравнение кодов")
        self.sync_scroll_var = tk.BooleanVar(value=True)
        self._last_highlights = None

        self._build_ui()

    def _build_ui(self):
        diff_header = tk.Frame(self, bg="#f8f9fa")
        diff_header.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            diff_header,
            text="Режим просмотра:",
            font=("Segoe UI", 10, "bold"),
            bg="#f8f9fa",
            fg="#3c4043",
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.diff_mode_dropdown = RoundedDropdown(
            diff_header,
            textvariable=self.diff_mode_var,
            values=["Сравнение кодов", "Сравнение токенов", "Оптимизированный ассемблер"],
            command=self._on_mode_change,
            width=220,
            height=30,
            radius=15,
        )
        self.diff_mode_dropdown.pack(side=tk.LEFT)

        self.sync_switch = ToggleSwitch(
            diff_header,
            text="Синхронная прокрутка",
            variable=self.sync_scroll_var,
        )
        self.sync_switch.pack(side=tk.LEFT, padx=(16, 0))

        self.legend_frame = tk.Frame(diff_header, bg="#f8f9fa")
        self.legend_frame.pack(side=tk.RIGHT)

        ColorPillBadge(self.legend_frame, color="#9e4a10", width=26, height=12).pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(self.legend_frame, text="Отличия", font=("Segoe UI", 9), bg="#f8f9fa", fg="#3c4043").pack(side=tk.LEFT)

        diff_boxes = tk.Frame(self, bg="#f8f9fa")
        diff_boxes.pack(fill=tk.X)
        diff_boxes.columnconfigure(0, weight=1)
        diff_boxes.columnconfigure(1, weight=1)

        self.diff_text_a, self.v_scroll_a, self.h_scroll_a = self._create_code_box(
            diff_boxes, title="1-ая программа", col=0, padx=(0, 8), side="a"
        )
        self.diff_text_b, self.v_scroll_b, self.h_scroll_b = self._create_code_box(
            diff_boxes, title="2-ая программа", col=1, padx=(8, 0), side="b"
        )

    def _create_code_box(self, parent, title: str, col: int, padx: tuple[int, int], side: str):
        wrap = tk.Frame(parent, bg="#f8f9fa")
        wrap.grid(row=0, column=col, sticky="nsew", padx=padx)

        tk.Label(
            wrap, text=title, font=("Segoe UI", 9, "bold"), bg="#f8f9fa", fg="#5f6368"
        ).pack(anchor="w", pady=(0, 4))

        card = RoundedFrame(wrap, bg_color="#0d1117", border_color="#30363d", radius=14, height=250)
        card.pack(fill=tk.BOTH, expand=True)

        inner = card.inner_frame
        inner.rowconfigure(0, weight=1)
        inner.columnconfigure(0, weight=1)

        text_widget = tk.Text(
            inner,
            wrap=tk.NONE,
            font=("Consolas", 10),
            bg="#0d1117",
            fg="#e6edf3",
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            state=tk.DISABLED,
        )
        text_widget.grid(row=0, column=0, sticky="nsew")

        v_scroll = DarkScrollbar(
            inner,
            orient="vertical",
            on_drag=lambda ratio, s=side: self._on_scrollbar_drag("y", ratio, s),
        )
        v_scroll.grid(row=0, column=1, sticky="ns", padx=(4, 0))

        h_scroll = DarkScrollbar(
            inner,
            orient="horizontal",
            on_drag=lambda ratio, s=side: self._on_scrollbar_drag("x", ratio, s),
        )
        h_scroll.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        text_widget.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        text_widget.tag_configure("lineno", foreground="#6e7681", background="#0d1117")
        text_widget.tag_configure("neutral", foreground="#e6edf3", background="#0d1117")
        text_widget.tag_configure("diff_line", foreground="#e6edf3", background="#2a1a0e")
        text_widget.tag_configure("diff_token", foreground="#ffffff", background="#9e4a10")

        for w in (text_widget, v_scroll, h_scroll):
            w.bind("<MouseWheel>", lambda e, s=side: self._on_wheel(e, s))
            w.bind("<Button-4>", lambda e, s=side: self._on_wheel(e, s, linux_step=-1))
            w.bind("<Button-5>", lambda e, s=side: self._on_wheel(e, s, linux_step=1))
            w.bind("<Shift-MouseWheel>", lambda e, s=side: self._on_horizontal_wheel(e, s))

        return text_widget, v_scroll, h_scroll

    def _target_widgets(self, source_side: str) -> tuple[tk.Text, ...]:
        if self.sync_scroll_var.get():
            return (self.diff_text_a, self.diff_text_b)
        return (self.diff_text_a,) if source_side == "a" else (self.diff_text_b,)

    def _on_scrollbar_drag(self, axis: str, ratio: float, source_side: str):
        for widget in self._target_widgets(source_side):
            if axis == "y":
                lo, hi = widget.yview()
                max_lo = max(0.0, 1.0 - (hi - lo))
                widget.yview_moveto(ratio * max_lo)
            else:
                lo, hi = widget.xview()
                max_lo = max(0.0, 1.0 - (hi - lo))
                widget.xview_moveto(ratio * max_lo)

    def _on_wheel(self, event, source_side: str, linux_step: int | None = None):
        if linux_step is not None:
            step = linux_step
        else:
            direction = -1 if event.delta > 0 else 1
            notches = max(1, abs(event.delta) // 120)
            step = direction * notches

        for widget in self._target_widgets(source_side):
            widget.yview_scroll(step, "units")

        return "break"

    def _on_horizontal_wheel(self, event, source_side: str):
        direction = -1 if event.delta > 0 else 1
        notches = max(1, abs(event.delta) // 120)
        step = direction * notches * 3

        for widget in self._target_widgets(source_side):
            widget.xview_scroll(step, "units")

        return "break"

    def _on_mode_change(self, _=None):
        if self._last_highlights:
            self.render(self._last_highlights)

    def clear(self):
        self._last_highlights = None
        if self.diff_mode_var.get() != "Оптимизированный ассемблер" and not self.legend_frame.winfo_ismapped():
            self.legend_frame.pack(side=tk.RIGHT)
        for widget in (self.diff_text_a, self.diff_text_b):
            widget.configure(state=tk.NORMAL)
            widget.delete("1.0", tk.END)
            widget.yview_moveto(0.0)
            widget.xview_moveto(0.0)
            widget.configure(state=tk.DISABLED)

    def _render_single(self, widget: tk.Text, lines_data: list):
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)

        total = len(lines_data)
        for idx, line_info in enumerate(lines_data):
            line_no = line_info["line_no"]
            line_tag = line_info["line_tag"]
            prefix = f"{line_no:>4}.  " if line_no is not None else "       "
            widget.insert(tk.END, prefix, "lineno")

            for seg_text, seg_tag in line_info["segments"]:
                widget.insert(tk.END, seg_text, seg_tag)

            if idx < total - 1:
                widget.insert(tk.END, "\n", line_tag)

        widget.yview_moveto(0.0)
        widget.xview_moveto(0.0)
        widget.configure(state=tk.DISABLED)

    def _render_asm(self, widget: tk.Text, asm_text: str | None):
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)

        if not asm_text:
            widget.insert(tk.END, "Оптимизированный ассемблер доступен только при проверке C++", "neutral")
            widget.yview_moveto(0.0)
            widget.xview_moveto(0.0)
            widget.configure(state=tk.DISABLED)
            return

        lines = asm_text.splitlines()
        total = len(lines)
        for idx, line in enumerate(lines, start=1):
            widget.insert(tk.END, f"{idx:>4}.  ", "lineno")
            widget.insert(tk.END, line, "neutral")
            if idx < total:
                widget.insert(tk.END, "\n", "neutral")

        widget.yview_moveto(0.0)
        widget.xview_moveto(0.0)
        widget.configure(state=tk.DISABLED)

    def render(self, highlight_data: dict | None):
        self._last_highlights = highlight_data
        if not highlight_data:
            return

        mode = self.diff_mode_var.get()
        if mode == "Оптимизированный ассемблер":
            self.legend_frame.pack_forget()
            self._render_asm(self.diff_text_a, highlight_data.get("asm_a"))
            self._render_asm(self.diff_text_b, highlight_data.get("asm_b"))
            return

        if not self.legend_frame.winfo_ismapped():
            self.legend_frame.pack(side=tk.RIGHT)

        mode_key = "code" if mode == "Сравнение кодов" else "tokens"
        mode_data = highlight_data.get(mode_key)
        if mode_data:
            self._render_single(self.diff_text_a, mode_data["left"])
            self._render_single(self.diff_text_b, mode_data["right"])
