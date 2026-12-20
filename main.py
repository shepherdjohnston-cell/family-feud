"""Family Feud Game Maker - run with: python main.py"""
import tkinter as tk
from tkinter import messagebox

from model.database import Database
from controller.game_controller import GameController
from view.menu_view import MenuView, EditorView
from view.judge_view import JudgeView
from view.player_view import PlayerView
from view.theme import CREAM, NAVY
from view.widgets import setup_styles


class App(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.title("Family Feud Game Maker")
        self.geometry("1150x800")
        self.minsize(950, 700)
        self.configure(bg=CREAM)
        setup_styles(self)
        self.option_add("*Font", "Arial 12")
        self.db = db
        self.ctl = GameController(db)
        self.player_win = None
        self.menu()

    def _show(self, cls, *args):
        for w in self.winfo_children():
            if not isinstance(w, tk.Toplevel):
                w.destroy()
        cls(self, *args).pack(fill="both", expand=True)

    def menu(self):
        self._close_player()
        self._show(MenuView, self.ctl, self.edit, self.edit, self.play)

    def edit(self, game_id=None):
        self._show(EditorView, self.ctl, game_id, self.menu)

    def play(self, game_id):
        game_ctl = GameController(self.db)  # fresh state for each play-through
        game_ctl.start(game_id)
        self._close_player()
        self.player_win = tk.Toplevel(self)
        self.player_win.title("Family Feud - Players")
        self.player_win.geometry("1280x720+60+60")
        self.player_win.configure(bg=NAVY)
        self.player_win.bind("<F11>", lambda e: self.player_win.attributes(
            "-fullscreen", not self.player_win.attributes("-fullscreen")))
        self.player_win.bind("<Escape>", lambda e: self.player_win.attributes("-fullscreen", False))
        PlayerView(self.player_win, game_ctl)
        self._show(JudgeView, game_ctl, self.menu)

    def _close_player(self):
        if self.player_win is not None and self.player_win.winfo_exists():
            self.player_win.destroy()
        self.player_win = None


def main():
    try:
        db = Database()
    except Exception as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Can't start", f"Could not connect to MySQL:\n\n{e}")
        return
    App(db).mainloop()


if __name__ == "__main__":
    main()
