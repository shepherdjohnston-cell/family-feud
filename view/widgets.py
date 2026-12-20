"""Rounded cards and buttons (Tkinter has none built in)."""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from view.theme import *


def shade(color, amt=0.18):
    h = color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(v + (255 - v) * amt) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def round_rect(cv, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class Card(tk.Frame):
    """A rounded panel. Put your widgets in card.body. `bg` = color of whatever it sits on."""

    def __init__(self, parent, fill=WHITE, bg=CREAM, radius=24, pad=14, border=None, bw=0):
        super().__init__(parent, bg=bg)
        self.fill, self.radius, self.border, self.bw = fill, radius, border, bw
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, width=1, height=1)
        self.cv.grid(row=0, column=0, sticky="nsew")
        self.body = tk.Frame(self, bg=fill)
        self.body.grid(row=0, column=0, sticky="nsew", padx=pad, pady=pad)
        self.cv.bind("<Configure>", self._draw)

    def _draw(self, e):
        self.cv.delete("all")
        round_rect(self.cv, 2, 2, e.width - 2, e.height - 2, self.radius, fill=self.fill,
                   outline=self.border or self.fill, width=self.bw or 1)


class RoundButton(tk.Canvas):
    """state: 'normal' (clickable), 'locked' (not clickable, keeps its colors), 'disabled' (greyed out)."""

    def __init__(self, parent, text, command=None, fill=GOLD, fg=NAVY, font=(FONT, 14, "bold"),
                 bg=CREAM, radius=18, padx=24, pady=10, state="normal", anchor="center", right=""):
        f = tkfont.Font(font=font)
        w = f.measure(text + ("     " + right if right else "")) + 2 * padx
        h = f.metrics("linespace") + 2 * pady
        super().__init__(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0)
        self.text, self.right, self.cmd, self.font_ = text, right, command, font
        self.radius, self.padx, self.anchor_ = radius, padx, anchor
        self.fg = "#9A8F78" if state == "disabled" else fg
        self.base = GREY if state == "disabled" else fill
        self.cur = self.base
        if state == "normal":
            self.config(cursor="hand2")
            self.bind("<Enter>", lambda e: self._set(shade(self.base)))
            self.bind("<Leave>", lambda e: self._set(self.base))
            self.bind("<ButtonRelease-1>", self._click)
        self.bind("<Configure>", lambda e: self._draw())

    def _set(self, color):
        self.cur = color
        self._draw()

    def _click(self, e):
        if self.cmd and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.cmd()

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        round_rect(self, 1, 1, w - 1, h - 1, self.radius, fill=self.cur, outline=self.cur)
        wrap = max(20, w - 2 * self.padx - (90 if self.right else 0))
        if self.anchor_ == "center":
            self.create_text(w / 2, h / 2, text=self.text, font=self.font_, fill=self.fg, width=wrap)
        else:
            self.create_text(self.padx, h / 2, text=self.text, font=self.font_, fill=self.fg, anchor="w", width=wrap)
        if self.right:
            self.create_text(w - self.padx, h / 2, text=self.right, font=self.font_, fill=self.fg, anchor="e")


def styled_entry(parent, var=None, width=20, size=14, justify="left"):
    return tk.Entry(parent, textvariable=var, width=width, font=(FONT, size), justify=justify, bg=WHITE,
                    fg=INK, insertbackground=INK, relief="flat", highlightthickness=2,
                    highlightbackground=SAND, highlightcolor=ORANGE)


def setup_styles(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=46,
                font=(FONT, 15), borderwidth=0)
    s.configure("Treeview.Heading", background=GOLD, foreground=NAVY, font=(FONT, 14, "bold"),
                relief="flat", padding=8)
    s.map("Treeview", background=[("selected", ORANGE)], foreground=[("selected", "white")])
    s.map("Treeview.Heading", background=[("active", GOLD)])
