"""VIEW: home screen listing games, plus the game editor."""
import tkinter as tk
from tkinter import ttk, messagebox
from view.theme import *
from view.widgets import Card, RoundButton, styled_entry


class MenuView(tk.Frame):
    def __init__(self, master, ctl, on_new, on_edit, on_play):
        super().__init__(master, bg=CREAM)
        self.ctl, self.on_new, self.on_edit, self.on_play = ctl, on_new, on_edit, on_play
        hdr = Card(self, fill=NAVY, bg=CREAM, radius=34, pad=22)
        hdr.pack(fill="x", padx=32, pady=(26, 12))
        tk.Label(hdr.body, text="FAMILY FEUD", font=(FONT, 38, "bold"), fg=GOLD, bg=NAVY).pack()
        tk.Label(hdr.body, text="Game Maker   •   create, edit and play your games", font=(FONT, 14),
                 fg=CREAM, bg=NAVY).pack()

        lc = Card(self, fill=WHITE, bg=CREAM, radius=28, pad=16)
        lc.pack(fill="both", expand=True, padx=32, pady=8)
        self.tree = ttk.Treeview(lc.body, columns=("title", "date"), show="headings", selectmode="browse")
        self.tree.heading("title", text="Game", anchor="w")
        self.tree.heading("date", text="Date Created", anchor="w")
        self.tree.column("title", width=520, anchor="w")
        self.tree.column("date", width=220, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self._play())

        bar = tk.Frame(self, bg=CREAM)
        bar.pack(fill="x", padx=32, pady=(10, 26))
        buttons = (("＋  New Game", on_new, GOLD, NAVY), ("▶  Play", self._play, ORANGE, "white"),
                   ("Edit", self._edit, SAND, INK), ("Delete", self._delete, RED, "white"))
        for i, (text, cmd, fill, fg) in enumerate(buttons):
            bar.columnconfigure(i, weight=1, uniform="b")
            RoundButton(bar, text, cmd, fill=fill, fg=fg, font=(FONT, 16, "bold"), pady=14).grid(
                row=0, column=i, sticky="ew", padx=6)
        for gid, title, created in ctl.list_games():
            self.tree.insert("", "end", iid=str(gid), values=(title, created.strftime("%b %d, %Y")))

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Pick a game", "Click a game in the list first.")
            return None
        return int(sel[0])

    def _play(self):
        gid = self._selected()
        if gid:
            self.on_play(gid)

    def _edit(self):
        gid = self._selected()
        if gid:
            self.on_edit(gid)

    def _delete(self):
        gid = self._selected()
        if gid and messagebox.askyesno("Delete", "Delete this game and its play history? This can't be undone."):
            self.ctl.delete_game(gid)
            self.tree.delete(str(gid))


class EditorView(tk.Frame):
    def __init__(self, master, ctl, game_id, on_done):
        super().__init__(master, bg=CREAM)
        self.ctl, self.game_id, self.on_done = ctl, game_id, on_done
        self.cur = None
        self.title_var = tk.StringVar()
        if game_id:
            g = ctl.get_game(game_id)
            self.title_var.set(g["title"])
            self.questions = [{"text": q["text"], "answers": [(a, str(s)) for a, s in q["answers"]]}
                              for q in g["questions"]]
        else:
            self.questions = [self._blank()]

        head = Card(self, fill=NAVY, bg=CREAM, radius=26, pad=14)
        head.pack(fill="x", padx=24, pady=(20, 10))
        tk.Label(head.body, text="GAME TITLE", font=(FONT, 14, "bold"), fg=GOLD, bg=NAVY).pack(side="left", padx=(6, 12))
        styled_entry(head.body, self.title_var, size=16).pack(side="left", fill="x", expand=True, ipady=6)

        body = tk.Frame(self, bg=CREAM)
        body.pack(fill="both", expand=True, padx=24)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=2, uniform="e")
        body.columnconfigure(1, weight=5, uniform="e")

        left = Card(body, fill=WHITE, bg=CREAM, radius=26, pad=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(left.body, text="Questions", font=(FONT, 15, "bold"), fg=NAVY, bg=WHITE).pack(anchor="w", pady=(0, 6))
        self.lb = tk.Listbox(left.body, width=24, font=(FONT, 14), exportselection=False, relief="flat",
                             highlightthickness=0, bg=CREAM, fg=INK, selectbackground=ORANGE,
                             selectforeground="white", activestyle="none")
        self.lb.pack(fill="both", expand=True)
        self.lb.bind("<<ListboxSelect>>", self._on_select)
        btns = tk.Frame(left.body, bg=WHITE)
        btns.pack(fill="x", pady=(8, 0))
        for i, (text, cmd, fill, fg) in enumerate((("Add", self._add, GOLD, NAVY), ("Delete", self._del, RED, "white"),
                                                   ("▲", lambda: self._move(-1), SAND, INK), ("▼", lambda: self._move(1), SAND, INK))):
            btns.columnconfigure(i, weight=1)
            RoundButton(btns, text, cmd, fill=fill, fg=fg, bg=WHITE, font=(FONT, 12, "bold"), padx=8, pady=6,
                        radius=14).grid(row=0, column=i, sticky="ew", padx=2)

        right = Card(body, fill=WHITE, bg=CREAM, radius=26, pad=16)
        right.grid(row=0, column=1, sticky="nsew")
        rb = right.body
        rb.columnconfigure(1, weight=1)
        tk.Label(rb, text="Question", font=(FONT, 14, "bold"), fg=NAVY, bg=WHITE).grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.q_var = tk.StringVar()
        styled_entry(rb, self.q_var, size=15).grid(row=0, column=1, columnspan=2, sticky="ew", ipady=6)
        tk.Label(rb, text="Answers — highest score first (up to 10)", font=(FONT, 12, "italic"), fg=ORANGE,
                 bg=WHITE).grid(row=1, column=0, columnspan=3, sticky="w", pady=(10, 4))
        self.rows = []
        for k in range(10):
            rb.rowconfigure(k + 2, weight=1)
            a, s = tk.StringVar(), tk.StringVar()
            s.trace_add("write", lambda *_: self._total())
            tk.Label(rb, text=f"{k + 1}", font=(FONT, 13, "bold"), fg=NAVY, bg=GOLD, width=3).grid(row=k + 2, column=0, pady=3)
            styled_entry(rb, a, size=13).grid(row=k + 2, column=1, sticky="ew", padx=8, ipady=4)
            styled_entry(rb, s, width=6, size=13, justify="center").grid(row=k + 2, column=2, ipady=4)
            self.rows.append((a, s))
        self.total = tk.Label(rb, font=(FONT, 16, "bold"), bg=WHITE)
        self.total.grid(row=12, column=0, columnspan=3, pady=(8, 0))

        foot = tk.Frame(self, bg=CREAM)
        foot.pack(fill="x", padx=24, pady=16)
        foot.columnconfigure((0, 1), weight=1, uniform="f")
        RoundButton(foot, "Save Game", self._save, fill=GOLD, font=(FONT, 18, "bold"), pady=12).grid(row=0, column=0, sticky="ew", padx=6)
        RoundButton(foot, "Cancel", on_done, fill=SAND, fg=INK, font=(FONT, 18, "bold"), pady=12).grid(row=0, column=1, sticky="ew", padx=6)
        self._goto(0)

    @staticmethod
    def _blank():
        return {"text": "", "answers": []}

    def _collect(self):
        if self.cur is not None and self.cur < len(self.questions):
            self.questions[self.cur] = {"text": self.q_var.get(),
                                        "answers": [(a.get(), s.get()) for a, s in self.rows]}

    def _load(self, i):
        q = self.questions[i]
        self.q_var.set(q["text"])
        for k, (a, s) in enumerate(self.rows):
            ans = q["answers"][k] if k < len(q["answers"]) else ("", "")
            a.set(ans[0])
            s.set(ans[1])
        self._total()

    def _goto(self, i):
        self._collect()
        self.cur = i
        self.lb.delete(0, "end")
        for n, q in enumerate(self.questions, 1):
            self.lb.insert("end", f" {n}. {q['text'][:22] or '(new question)'}")
        self.lb.selection_set(i)
        self._load(i)

    def _on_select(self, _e):
        sel = self.lb.curselection()
        if sel and sel[0] != self.cur:
            self._goto(sel[0])

    def _total(self):
        t = sum(int(s.get()) for _, s in self.rows if s.get().strip().isdigit())
        self.total.config(text=f"Total: {t} / 100", fg="#2E8B3E" if t == 100 else RED)

    def _add(self):
        self._collect()
        self.questions.append(self._blank())
        self.cur = None
        self._goto(len(self.questions) - 1)

    def _del(self):
        del self.questions[self.cur]
        if not self.questions:
            self.questions.append(self._blank())
        i = min(self.cur, len(self.questions) - 1)
        self.cur = None
        self._goto(i)

    def _move(self, d):
        self._collect()
        j = self.cur + d
        if 0 <= j < len(self.questions):
            self.questions[self.cur], self.questions[j] = self.questions[j], self.questions[self.cur]
            self.cur = None
            self._goto(j)

    def _save(self):
        self._collect()
        err = self.ctl.save_game(self.game_id, self.title_var.get(), self.questions)
        if err:
            messagebox.showwarning("Almost there", err)
        else:
            messagebox.showinfo("Saved", "Your game was saved!")
            self.on_done()
