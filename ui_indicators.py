import tkinter as tk


class RoundedProgressBar(tk.Canvas):
    def __init__(
        self,
        parent,
        height: int = 10,
        maximum: float = 100.0,
        value: float = 0.0,
        track_color: str | None = None,
        fill_color: str | None = None,
        bg_color: str | None = None,
        progress_color: str | None = None,
        bar_color: str | None = None,
        fg_color: str | None = None,
        bg: str | None = None,
        radius: int | None = None,
        **kwargs,
    ):
        if bg is None:
            try:
                bg = parent.cget("bg")
            except tk.TclError:
                bg = "#f8f9fa"

        self._bar_h = height
        self._maximum = max(1e-6, float(maximum))
        self._value = max(0.0, min(self._maximum, float(value)))
        self._track_color = track_color or bg_color or "#e8eaed"
        self._fill_color = fill_color or progress_color or bar_color or fg_color or "#1a73e8"

        canvas_kw = {"height": height, "bg": bg, "highlightthickness": 0, "bd": 0}
        if "width" in kwargs:
            canvas_kw["width"] = kwargs.pop("width")

        super().__init__(parent, **canvas_kw)
        self.bind("<Configure>", lambda _: self._draw())

    def cget(self, key: str):
        if key == "value":
            return self._value
        if key == "maximum":
            return self._maximum
        return super().cget(key)

    __getitem__ = cget

    def configure(self, cnf=None, **kw):
        if cnf is None and not kw:
            return super().configure()

        opts = {}
        if isinstance(cnf, dict):
            opts.update(cnf)
        elif cnf is not None:
            return super().configure(cnf, **kw)
        opts.update(kw)

        redraw_needed = False
        if "maximum" in opts:
            self._maximum = max(1e-6, float(opts.pop("maximum")))
            redraw_needed = True
        if "value" in opts:
            self._value = max(0.0, min(self._maximum, float(opts.pop("value"))))
            redraw_needed = True

        res = super().configure(opts) if opts else None
        if redraw_needed:
            self._draw()
        return res

    config = configure

    def __setitem__(self, key: str, value):
        if key in ("value", "maximum"):
            self.configure(**{key: value})
        else:
            super().__setitem__(key, value)

    def set_progress(self, value: float | int):
        self.configure(value=value)

    set = set_progress
    set_value = set_progress
    update_progress = set_progress

    def _draw_capsule(self, x1: int, y1: int, x2: int, y2: int, color: str):
        d = max(2, y2 - y1)
        if x2 - x1 <= d:
            self.create_oval(x1, y1, x1 + d, y2, fill=color, outline=color, width=1)
            return
        r = d // 2
        self.create_oval(x1, y1, x1 + d, y2, fill=color, outline=color, width=1)
        self.create_oval(x2 - d, y1, x2, y2, fill=color, outline=color, width=1)
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=color, outline=color, width=1)

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 4 or h <= 2:
            return

        pad = 1
        x1, y1 = pad, pad
        x2, y2 = w - 1 - pad, h - 1 - pad

        self._draw_capsule(x1, y1, x2, y2, self._track_color)

        progress = max(0.0, min(1.0, self._value / self._maximum))
        if progress > 0:
            fill_x2 = x1 + round((x2 - x1) * progress)
            if fill_x2 > x1:
                self._draw_capsule(x1, y1, min(x2, max(fill_x2, x1 + (y2 - y1))), y2, self._fill_color)


class ColorPillBadge(tk.Canvas):
    def __init__(self, parent, color: str = "#9e4a10", width: int = 26, height: int = 12, bg: str | None = None):
        if bg is None:
            try:
                bg = parent.cget("bg")
            except tk.TclError:
                bg = "#f8f9fa"

        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0)
        self._pill_w = width
        self._pill_h = height
        self._color = color
        self._draw_pill()

    def _draw_pill(self):
        self.delete("all")
        pad = 1
        x1, y1 = pad, pad
        x2, y2 = self._pill_w - 1 - pad, self._pill_h - 1 - pad
        d = max(2, y2 - y1)
        r = d // 2
        c = self._color

        self.create_oval(x1, y1, x1 + d, y2, fill=c, outline=c, width=1)
        self.create_oval(x2 - d, y1, x2, y2, fill=c, outline=c, width=1)
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=c, outline=c, width=1)
