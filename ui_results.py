import tkinter as tk
from ui_frames import RoundedFrame


class ResultsPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f8f9fa")
        self._build_ui()

    def _build_ui(self):
        self.scores_frame = tk.Frame(self, bg="#f8f9fa")
        self.scores_frame.pack(anchor="center", pady=(2, 10))
        self._render_single_score("-- %", "#5f6368")

        self.criteria_frame = tk.Frame(self, bg="#f8f9fa")
        self.criteria_frame.pack(fill=tk.X)
        self.empty_label = tk.Label(
            self.criteria_frame,
            text="Загрузите файлы или вставьте код, после чего запустите проверку",
            font=("Segoe UI", 10),
            bg="#f8f9fa",
            fg="#5f6368",
        )
        self.empty_label.pack(anchor="center", pady=6)

    @staticmethod
    def _score_color(pct):
        if pct is None:
            return "#5f6368"
        if pct < 30:
            return "#1e8e3e"
        if pct < 60:
            return "#f9ab00"
        return "#d93025"

    def _clear_scores(self):
        for widget in self.scores_frame.winfo_children():
            widget.destroy()

    def _render_single_score(self, text: str, color: str):
        self._clear_scores()
        tk.Label(
            self.scores_frame,
            text=text,
            font=("Segoe UI", 34, "bold"),
            bg="#f8f9fa",
            fg=color,
        ).pack(anchor="center")

    def _render_dual_scores(self, gcc_pct, combined_pct):
        self._clear_scores()

        left_box = tk.Frame(self.scores_frame, bg="#f8f9fa")
        left_box.pack(side=tk.LEFT, padx=(0, 32))
        tk.Label(
            left_box,
            text="Итог по GCC",
            font=("Segoe UI", 10, "bold"),
            bg="#f8f9fa",
            fg="#5f6368",
        ).pack(anchor="center")
        gcc_text = f"{gcc_pct}%" if gcc_pct is not None else "--%"
        tk.Label(
            left_box,
            text=gcc_text,
            font=("Segoe UI", 34, "bold"),
            bg="#f8f9fa",
            fg=self._score_color(gcc_pct),
        ).pack(anchor="center")

        right_box = tk.Frame(self.scores_frame, bg="#f8f9fa")
        right_box.pack(side=tk.LEFT, padx=(32, 0))
        tk.Label(
            right_box,
            text="Среднее",
            font=("Segoe UI", 10, "bold"),
            bg="#f8f9fa",
            fg="#5f6368",
        ).pack(anchor="center")
        tk.Label(
            right_box,
            text=f"{combined_pct}%",
            font=("Segoe UI", 34, "bold"),
            bg="#f8f9fa",
            fg=self._score_color(combined_pct),
        ).pack(anchor="center")

    def clear_criteria(self):
        for widget in self.criteria_frame.winfo_children():
            widget.destroy()
        for col in range(4):
            self.criteria_frame.columnconfigure(col, weight=0, uniform="")
        self.empty_label = tk.Label(self.criteria_frame, font=("Segoe UI", 10), bg="#f8f9fa")

    def reset(self, message: str):
        self._render_single_score("-- %", "#5f6368")
        self.clear_criteria()
        self.empty_label.configure(text=message, fg="#5f6368")
        self.empty_label.pack(anchor="center", pady=6)

    def show_results(self, result: dict):
        pct = result.get("percent", 0)

        if result.get("has_gcc"):
            self._render_dual_scores(result.get("gcc_percent"), pct)
        else:
            self._render_single_score(f"{pct}%", self._score_color(pct))

        self.clear_criteria()

        criteria_list = result.get("criteria", [])
        total = len(criteria_list)
        for idx, c in enumerate(criteria_list):
            self.criteria_frame.columnconfigure(idx, weight=1, uniform="crit")
            if total <= 1:
                padx = (0, 0)
            elif idx == 0:
                padx = (0, 6)
            elif idx == total - 1:
                padx = (6, 0)
            else:
                padx = (6, 6)

            card = RoundedFrame(
                self.criteria_frame,
                bg_color="#ffffff",
                border_color="#dadce0",
                radius=14,
                height=115,
                inner_pad=12,
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=padx, pady=2)
            val_str = f"{c['value']}%" if c.get("value") is not None else "--%"
            tk.Label(
                card.inner_frame,
                text=f"{c['name']}: {val_str}",
                font=("Segoe UI", 10, "bold"),
                bg="#ffffff",
                fg="#202124",
                anchor="w",
                justify=tk.LEFT,
            ).pack(fill=tk.X, pady=(0, 4))
            note_lbl = tk.Label(
                card.inner_frame,
                text=c["note"],
                font=("Segoe UI", 9),
                bg="#ffffff",
                fg="#5f6368",
                anchor="w",
                justify=tk.LEFT,
                wraplength=200,
            )
            note_lbl.pack(fill=tk.X)
            card.inner_frame.bind(
                "<Configure>",
                lambda e, lbl=note_lbl: lbl.configure(wraplength=max(100, e.width - 8)),
            )
