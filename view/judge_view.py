"""VIEW: the judge's control screen (same flow as the players' screen, plus controls)."""
import tkinter as tk
from tkinter import messagebox
from view.theme import *
from view.widgets import Card, RoundButton, styled_entry


def lab(parent, text, size=14, fg=INK, bg=WHITE, bold=True, **kw):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"), fg=fg, bg=bg, **kw)


class JudgeView(tk.Frame):
    def __init__(self, master, ctl, on_exit):
        super().__init__(master, bg=CREAM)
        self.ctl, self.on_exit = ctl, on_exit
        ctl.subscribe(self.refresh)
        self.refresh()

    def refresh(self, event=None):
        if not self.winfo_exists():
            return
        for w in self.winfo_children():
            w.destroy()
        hdr = Card(self, fill=NAVY, bg=CREAM, radius=26, pad=12)
        hdr.pack(fill="x", padx=24, pady=(18, 10))
        lab(hdr.body, "JUDGE CONTROLS", 20, GOLD, NAVY).pack(side="left", padx=8)
        RoundButton(hdr.body, "Quit Game", self._quit, fill=RED, fg="white", bg=NAVY, font=(FONT, 12, "bold"),
                    padx=16, pady=6).pack(side="right")
        self.main = tk.Frame(self, bg=CREAM)
        self.main.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        steps = {"teams": self._teams, "question": self._question, "buzzer": self._buzzer,
                 "board": self._board, "steal": self._board, "round_over": self._board, "end": self._end}
        steps.get(self.ctl.phase, lambda: None)()

    def _quit(self):
        if messagebox.askyesno("Quit", "Quit this game and go back to the menu?"):
            self.on_exit()

    def _teams(self):
        card = Card(self.main, fill=WHITE, bg=CREAM, radius=32, pad=40)
        card.pack(expand=True, padx=120)
        b = card.body
        lab(b, "Enter the team names", 24, NAVY).pack(pady=(0, 20))
        e = []
        for n in (1, 2):
            lab(b, f"Team {n}", 15).pack(anchor="w")
            ent = styled_entry(b, width=30, size=20, justify="center")
            ent.pack(pady=(4, 16), ipady=8, fill="x")
            e.append(ent)
        e[0].focus()
        RoundButton(b, "Confirm & Start", lambda: self.ctl.set_teams(e[0].get(), e[1].get()),
                    fill=GOLD, bg=WHITE, font=(FONT, 20, "bold"), pady=14).pack(fill="x", pady=(10, 0))

    def _question(self):
        c = self.ctl
        card = Card(self.main, fill=WHITE, bg=CREAM, radius=32, pad=40)
        card.pack(expand=True, fill="both", padx=60, pady=30)
        b = card.body
        lab(b, f"QUESTION {c.q + 1} OF {len(c.game['questions'])}", 16, ORANGE).pack()
        lab(b, c.question["text"], 30, NAVY, wraplength=800).pack(expand=True)
        RoundButton(b, "Next  ▶", c.next, fill=GOLD, bg=WHITE, font=(FONT, 22, "bold"), pady=16).pack(fill="x")

    def _buzzer(self):
        c, m = self.ctl, self.main
        card = Card(m, fill=NAVY, bg=CREAM, radius=28, pad=18)
        card.pack(fill="x", pady=(10, 14))
        lab(card.body, c.question["text"], 18, "white", NAVY, wraplength=900).pack()
        lab(m, "Who buzzed in first?", 24, NAVY, CREAM).pack(pady=(0, 12))
        row = tk.Frame(m, bg=CREAM)
        row.pack(fill="both", expand=True)
        row.rowconfigure(0, weight=1)
        row.columnconfigure((0, 1), weight=1, uniform="b")
        for t in (0, 1):
            RoundButton(row, c.names[t], lambda t=t: c.buzzer(t), fill=(GOLD, ORANGE)[t], fg=NAVY if t == 0 else "white",
                        font=(FONT, 32, "bold"), radius=36, pady=40).grid(row=0, column=t, sticky="nsew", padx=10, pady=(0, 10))

    def _board(self):
        c, ph, m = self.ctl, self.ctl.phase, self.main
        m.rowconfigure(0, weight=1)
        m.columnconfigure(0, weight=3, uniform="j")
        m.columnconfigure(1, weight=2, uniform="j")

        left = Card(m, fill=WHITE, bg=CREAM, radius=28, pad=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        lb = left.body
        lb.columnconfigure(0, weight=1)
        over = ph == "round_over"
        for i, (t, sc) in enumerate(c.question["answers"]):
            lb.rowconfigure(i, weight=1, uniform="a")
            done = i in c.revealed
            fill = GREEN if done else (SAND if over else GOLD)
            RoundButton(lb, f"{i + 1}.  {t}", lambda i=i: c.reveal(i), fill=fill, fg="white" if done else INK,
                        bg=WHITE, font=(FONT, 17, "bold"), anchor="w", pady=8, right=f"{sc}" + ("  ✓" if done else ""),
                        state="locked" if done or over else "normal").grid(row=i, column=0, sticky="nsew", pady=4)

        right = tk.Frame(m, bg=CREAM)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        if ph == "board":
            msg = f"{c.names[c.control]} is playing. Click an answer when they get it right."
        elif ph == "steal":
            msg = f"STEAL! {c.names[c.steal_team]} gets one guess. Click their answer, or X if wrong."
        else:
            msg = f"Round over! {c.names[c.round_winner]} wins {c.pot} points."
        info = Card(right, fill=NAVY, bg=CREAM, radius=28, pad=16)
        info.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        lab(info.body, c.question["text"], 15, "white", NAVY, wraplength=380, justify="left").pack(anchor="w")
        lab(info.body, msg, 13, GOLD, NAVY, wraplength=380, justify="left").pack(anchor="w", pady=6)
        lab(info.body, f"Points on the board: {c.pot}", 14, "white", NAVY).pack(anchor="w")

        RoundButton(right, "✖  X", c.strike, fill=RED, fg="white", bg=CREAM, font=(FONT, 44, "bold"), radius=32,
                    pady=18, state="normal" if ph in ("board", "steal") else "disabled").grid(row=1, column=0, sticky="nsew", pady=(0, 10))

        sc = tk.Frame(right, bg=CREAM)
        sc.grid(row=2, column=0, sticky="ew")
        sc.columnconfigure((0, 1), weight=1, uniform="s")
        for t in (0, 1):
            card = Card(sc, fill=WHITE, bg=CREAM, radius=24, pad=10, border=ORANGE if c.turn == t else None, bw=3)
            card.grid(row=0, column=t, sticky="nsew", padx=4)
            lab(card.body, c.names[t] + ("  ▶" if c.turn == t else ""), 14, NAVY, wraplength=170).pack()
            lab(card.body, f"X: {c.strikes[t]}/3", 11, RED, bold=False).pack()
            var = tk.StringVar(value=str(c.scores[t]))
            styled_entry(card.body, var, width=6, size=20, justify="center").pack(pady=6, ipady=4, fill="x")
            RoundButton(card.body, "Set Score", lambda t=t, v=var: self._set(t, v), fill=SAND, bg=WHITE,
                        font=(FONT, 12, "bold"), padx=12, pady=6).pack(fill="x")

        if over:
            last = c.q + 1 >= len(c.game["questions"])
            RoundButton(right, "Finish Game" if last else "Next Question  ▶", c.next, fill=ORANGE, fg="white",
                        font=(FONT, 20, "bold"), pady=14).grid(row=3, column=0, sticky="ew", pady=(10, 0))

    def _set(self, team, var):
        try:
            self.ctl.set_score(team, int(var.get()))
        except ValueError:
            messagebox.showwarning("Score", "Please type a whole number.")

    def _end(self):
        c = self.ctl
        a, b = c.scores
        win = "It's a tie!" if a == b else f"{c.names[0 if a > b else 1]} wins!"
        card = Card(self.main, fill=WHITE, bg=CREAM, radius=32, pad=40)
        card.pack(expand=True, fill="both", padx=80, pady=40)
        lab(card.body, "GAME OVER", 20, ORANGE).pack()
        lab(card.body, f"{win}\n{c.names[0]}: {a}      {c.names[1]}: {b}", 32, NAVY, justify="center").pack(expand=True)
        RoundButton(card.body, "Back to Menu", self.on_exit, fill=GOLD, bg=WHITE, font=(FONT, 20, "bold"),
                    pady=14).pack(fill="x")
