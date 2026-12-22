import tkinter as tk


class DarkScrollbar(tk.Canvas):
    def __init__(self, parent, orient: str = "vertical", on_drag=None, thickness: int = 10):
        self.orient = orient
        self._on_drag = on_drag
        self._thickness = thickness
        self._lo = 0.0
        self._hi = 1.0
        self._hovered = False
        self._dragging = False
        self._drag_offset = 0.0
        self._thumb_start = 0.0
        self._thumb_end = 0.0

        size_kw = {"width": thickness} if orient == "vertical" else {"height": thickness}
        super().__init__(
            parent,
            bg="#0d1117",
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            **size_kw,
        )

        self.bind("<Configure>", lambda _: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_motion)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set(self, first, last):
        self._lo = max(0.0, min(1.0, float(first)))
        self._hi = max(0.0, min(1.0, float(last)))
        self._redraw()

    def _track_length(self) -> int:
        return self.winfo_height() if self.orient == "vertical" else self.winfo_width()

    def _redraw(self):
        self.delete("all")
        span = self._hi - self._lo
        track_len = self._track_length()

        if span >= 0.999 or track_len <= 10:
            self._thumb_start = 0.0
            self._thumb_end = 0.0
            return

        pad = 2
        usable = max(1, track_len - pad * 2)
        thumb_len = max(24.0, span * usable)
        movable = max(1.0, usable - thumb_len)
        max_lo = max(1e-6, 1.0 - span)
        ratio = max(0.0, min(1.0, self._lo / max_lo))

        start = pad + ratio * movable
        end = start + thumb_len
        self._thumb_start = start
        self._thumb_end = end

        if self._dragging:
            color = "#6e7681"
        elif self._hovered:
            color = "#484f58"
        else:
            color = "#30363d"

        line_w = 6
        r = line_w / 2
        center = self._thickness / 2

        if self.orient == "vertical":
            self.create_line(
                center, start + r, center, end - r,
                width=line_w, capstyle=tk.ROUND, fill=color,
            )
        else:
            self.create_line(
                start + r, center, end - r, center,
                width=line_w, capstyle=tk.ROUND, fill=color,
            )

    def _emit_ratio(self, pos: float):
        span = self._hi - self._lo
        track_len = self._track_length()
        if span >= 0.999 or track_len <= 10:
            return

        pad = 2
        usable = max(1, track_len - pad * 2)
        thumb_len = max(24.0, span * usable)
        movable = max(1.0, usable - thumb_len)

        new_start = max(0.0, min(movable, (pos - pad) - self._drag_offset))
        ratio = new_start / movable

        if self._on_drag:
            self._on_drag(ratio)

    def _on_enter(self, _):
        self._hovered = True
        self._redraw()

    def _on_leave(self, _):
        self._hovered = False
        self._redraw()

    def _on_press(self, event):
        if (self._hi - self._lo) >= 0.999:
            return

        pos = event.y if self.orient == "vertical" else event.x
        self._dragging = True

        if self._thumb_start <= pos <= self._thumb_end:
            self._drag_offset = pos - self._thumb_start
        else:
            self._drag_offset = (self._thumb_end - self._thumb_start) / 2
            self._emit_ratio(pos)

        self._redraw()

    def _on_motion(self, event):
        if not self._dragging:
            return
        pos = event.y if self.orient == "vertical" else event.x
        self._emit_ratio(pos)

    def _on_release(self, _):
        if self._dragging:
            self._dragging = False
            self._redraw()


class ToggleSwitch(tk.Frame):
    def __init__(
        self,
        parent,
        text: str,
        variable: tk.BooleanVar,
        width: int = 40,
        height: int = 22,
        on_color: str = "#34c759",
        off_color: str = "#cfd4da",
        bg_color: str = "#f8f9fa",
    ):
        super().__init__(parent, bg=bg_color, cursor="hand2")
        self.variable = variable
        self._switch_w = width
        self._switch_h = height
        self._on_color = on_color
        self._off_color = off_color
        self._pos = 1.0 if variable.get() else 0.0
        self._anim_job = None

        self.canvas = tk.Canvas(
            self,
            width=width,
            height=height,
            bg=bg_color,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.canvas.pack(side=tk.LEFT, padx=(0, 8))

        self.label = tk.Label(
            self,
            text=text,
            font=("Segoe UI", 9),
            bg=bg_color,
            fg="#3c4043",
            cursor="hand2",
        )
        self.label.pack(side=tk.LEFT)

        for w in (self, self.canvas, self.label):
            w.bind("<Button-1>", self._toggle)

        self.variable.trace_add("write", lambda *_: self._start_animation())
        self._draw()

    @staticmethod
    def _lerp_color(c1: str, c2: str, t: float) -> str:
        t = max(0.0, min(1.0, t))
        r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
        r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
        r = round(r1 + (r2 - r1) * t)
        g = round(g1 + (g2 - g1) * t)
        b = round(b1 + (b2 - b1) * t)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _toggle(self, _=None):
        self.variable.set(not self.variable.get())

    def _start_animation(self):
        if self._anim_job is not None:
            self.after_cancel(self._anim_job)
            self._anim_job = None
        self._animate()

    def _animate(self):
        if not self.winfo_exists():
            return

        target = 1.0 if self.variable.get() else 0.0
        diff = target - self._pos

        if abs(diff) <= 0.06:
            self._pos = target
            self._anim_job = None
            self._draw()
            return

        self._pos += diff * 0.35
        self._draw()
        self._anim_job = self.after(12, self._animate)

    def _draw(self):
        self.canvas.delete("all")
        w, h = self._switch_w, self._switch_h
        pad = 1
        x1, y1 = pad, pad
        x2, y2 = w - 1 - pad, h - 1 - pad
        d = y2 - y1
        r = d // 2

        track_color = self._lerp_color(self._off_color, self._on_color, self._pos)

        self.canvas.create_oval(
            x1, y1, x1 + d, y2, fill=track_color, outline=track_color, width=1
        )
        self.canvas.create_oval(
            x2 - d, y1, x2, y2, fill=track_color, outline=track_color, width=1
        )
        self.canvas.create_rectangle(
            x1 + r, y1, x2 - r, y2, fill=track_color, outline=track_color, width=1
        )

        inset = 2
        ky1 = y1 + inset
        ky2 = y2 - inset
        knob_d = ky2 - ky1
        min_x = x1 + inset
        max_x = x2 - inset - knob_d
        kx1 = round(min_x + (max_x - min_x) * self._pos)
        kx2 = kx1 + knob_d

        knob_outline = self._lerp_color("#b8c0c8", "#27a847", self._pos)
        self.canvas.create_oval(
            kx1, ky1, kx2, ky2,
            fill="#ffffff",
            outline=knob_outline,
            width=1,
        )
