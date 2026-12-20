"""VIEW: what the players see (put this window on the TV / second screen). Scales with window size."""
import tkinter as tk
from view.theme import *
from view.widgets import Card


class PlayerView(tk.Frame):
    def __init__(self, master, ctl):
        super().__init__(master, bg=BG)
        self.ctl = ctl
        self._size, self._job = (0, 0), None
        self.pack(fill="both", expand=True)
        ctl.subscribe(self.refresh)
        self.bind("<Configure>", self._resized)
        self.refresh()

    def _resized(self, e):
        if e.widget is self and (abs(e.width - self._size[0]) > 40 or abs(e.height - self._size[1]) > 40):
            self._size = (e.width, e.height)
            if self._job:
                self.after_cancel(self._job)
            self._job = self.after(200, self.refresh)

    def s(self, n):
        w, h = self._size if self._size[0] > 1 else (1280, 720)
        return max(6, int(n * min(w / 1280, h / 720)))

    def F(self, n):
        return (FONT, self.s(n), "bold")

    def refresh(self, event=None):
        if not self.winfo_exists():
            return
        for w in self.winfo_children():
            w.destroy()
        c, ph = self.ctl, self.ctl.phase
        if ph == "teams":
            self._msg("Family Feud", "Teams are getting ready...")
        elif ph == "question":
            self._msg(f"Question {c.q + 1} of {len(c.game['questions'])}", c.question["text"])
        elif ph == "buzzer":
            self._versus()
        elif ph in ("board", "steal", "round_over"):
            self._board()
        elif ph == "end":
            a, b = c.scores
            win = "It's a tie!" if a == b else f"{c.names[0 if a > b else 1]} wins!"
            self._msg("Game Over", f"{win}\n{c.names[0]}: {a}    {c.names[1]}: {b}")
        if event == "x":
            self._flash_x()

    def _msg(self, title, text):
        s, F = self.s, self.F
        card = Card(self, fill=TILE, bg=BG, radius=s(44), pad=s(40), border=GOLD, bw=6)
        card.pack(expand=True, fill="both", padx=s(80), pady=s(70))
        tk.Label(card.body, text=title.upper(), font=F(30), fg=GOLD, bg=TILE).pack(pady=(s(10), 0))
        tk.Label(card.body, text=text, font=F(54), fg="white", bg=TILE, wraplength=s(1000)).pack(expand=True)

    def _versus(self):
        s, F, c = self.s, self.F, self.ctl
        tk.Label(self, text="HANDS ON THE BUZZERS!", font=F(36), fg=GOLD, bg=BG).pack(pady=(s(50), 0))
        row = tk.Frame(self, bg=BG)
        row.pack(expand=True, fill="both", padx=s(60), pady=s(40))
        row.columnconfigure((0, 2), weight=4, uniform="t")
        row.columnconfigure(1, weight=1)
        row.rowconfigure(0, weight=1)
        for col, t in ((0, 0), (2, 1)):
            card = Card(row, fill=TILE, bg=BG, radius=s(44), pad=s(30), border=GOLD, bw=5)
            card.grid(row=0, column=col, sticky="nsew", padx=s(8))
            tk.Label(card.body, text=c.names[t], font=F(52), fg="white", bg=TILE, wraplength=s(440)).pack(expand=True)
        tk.Label(row, text="VS", font=F(60), fg=ORANGE, bg=BG).grid(row=0, column=1)

    def _board(self):
        c, s, F = self.ctl, self.s, self.F
        q = c.question
        root = tk.Frame(self, bg=BG)
        root.pack(fill="both", expand=True, padx=s(30), pady=s(20))
        root.columnconfigure(0, weight=1)
        for r, w in enumerate((2, 7, 3)):
            root.rowconfigure(r, weight=w)

        top = tk.Frame(root, bg=BG)
        top.grid(row=0, column=0, sticky="nsew")
        top.rowconfigure(0, weight=1)
        top.columnconfigure(0, weight=5)
        top.columnconfigure(1, weight=1)
        qc = Card(top, fill=GOLD, bg=BG, radius=s(34), pad=s(18))
        qc.grid(row=0, column=0, sticky="nsew", padx=(0, s(12)))
        tk.Label(qc.body, text=q["text"], font=F(32), fg=NAVY, bg=GOLD, wraplength=s(900)).pack(expand=True)
        pc = Card(top, fill=TEAMBG, bg=BG, radius=s(34), pad=s(10), border=GOLD, bw=4)
        pc.grid(row=0, column=1, sticky="nsew")
        tk.Label(pc.body, text="ROUND", font=F(14), fg=GOLD, bg=TEAMBG).pack()
        tk.Label(pc.body, text=str(c.pot), font=F(54), fg="white", bg=TEAMBG).pack(expand=True)

        mid = tk.Frame(root, bg=BG)
        mid.grid(row=1, column=0, sticky="nsew", pady=s(14))
        mid.columnconfigure((0, 1), weight=1, uniform="c")
        answers = q["answers"]
        half = (len(answers) + 1) // 2
        for r in range(half):
            mid.rowconfigure(r, weight=1, uniform="r")
        for i, (text, score) in enumerate(answers):
            col, row = (0, i) if i < half else (1, i - half)
            shown = i in c.revealed
            ghost = c.show_all and not shown
            fill = GOLD if shown else ("#2A4A9E" if ghost else TILE)
            tile = Card(mid, fill=fill, bg=BG, radius=s(26), pad=s(8), border=None if shown or ghost else DIM, bw=3)
            tile.grid(row=row, column=col, sticky="nsew", padx=s(8), pady=s(6))
            if shown or ghost:
                fg = NAVY if shown else DIM
                tk.Label(tile.body, text=text.upper(), font=F(24), bg=fill, fg=fg, anchor="w").pack(side="left", padx=s(14))
                tk.Label(tile.body, text=str(score), font=F(26), bg=fill, fg=fg).pack(side="right", padx=s(14))
            else:
                tk.Label(tile.body, text=str(i + 1), font=F(30), bg=fill, fg=GOLD).pack(expand=True)

        bot = tk.Frame(root, bg=BG)
        bot.grid(row=2, column=0, sticky="nsew")
        bot.columnconfigure((0, 1), weight=1, uniform="t")
        bot.rowconfigure(0, weight=1)
        for t in (0, 1):
            self._team(bot, t).grid(row=0, column=t, sticky="nsew", padx=s(8))

    def _team(self, parent, t):
        c, s, F = self.ctl, self.s, self.F
        on = c.turn == t
        fill, fg = (GOLD, NAVY) if on else (TEAMBG, "white")
        card = Card(parent, fill=fill, bg=BG, radius=s(34), pad=s(10), border=ORANGE if on else TILE, bw=4)
        b = card.body
        tk.Label(b, text=("▶ " if on else "") + c.names[t], font=F(24), bg=fill, fg=fg).pack()
        row = tk.Frame(b, bg=fill)
        row.pack(expand=True)
        tk.Label(row, text=str(c.scores[t]), font=F(60), bg=fill, fg=fg).pack(side="left", padx=s(24))
        off = "#C9A23A" if on else "#5C6FA8"
        for k in range(3):
            tk.Label(row, text="X", font=F(38), bg=fill, fg=RED if k < c.strikes[t] else off).pack(side="left", padx=s(4))
        return card

    def _flash_x(self):
        x = tk.Label(self, text="X", font=(FONT, self.s(300), "bold"), fg="white", bg=RED)
        x.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.4, relheight=0.75)
        self.after(1300, x.destroy)
