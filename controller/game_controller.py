"""CONTROLLER: validates game creation and runs the live game state machine.

Phases: teams -> question -> buzzer -> board -> (steal) -> round_over -> question ... -> end
"""


class GameController:
    def __init__(self, db):
        self.db = db
        self.listeners = []
        self.phase = "idle"

    # ---------- game creation / editing ----------
    def list_games(self):
        return self.db.list_games()

    def get_game(self, game_id):
        return self.db.get_game(game_id)

    def delete_game(self, game_id):
        self.db.delete_game(game_id)

    def save_game(self, game_id, title, questions):
        """Validate and save. Returns an error message, or None if saved."""
        title = title.strip()
        if not title:
            return "Please give your game a title."
        if self.db.title_taken(title, game_id):
            return "A game with that title already exists. Please pick a different title."
        clean = []
        for n, q in enumerate(questions, 1):
            text = q["text"].strip()
            rows = [(a.strip(), str(s).strip()) for a, s in q["answers"] if a.strip() or str(s).strip()]
            if not text and not rows:
                continue  # ignore completely blank questions
            if not text:
                return f"Question {n} needs question text."
            if not rows:
                return f"Question {n} needs at least one answer."
            answers = []
            for a, s in rows:
                if not a:
                    return f"Question {n}: one of the scores has no answer next to it."
                if not s.isdigit() or not 1 <= int(s) <= 100:
                    return f"Question {n}: \"{a}\" needs a score between 1 and 100."
                answers.append((a, int(s)))
            scores = [s for _, s in answers]
            if scores != sorted(scores, reverse=True):
                return f"Question {n}: answers must be listed from highest score to lowest."
            if sum(scores) != 100:
                return f"Question {n}: scores add up to {sum(scores)}, but they must add up to 100."
            clean.append({"text": text, "answers": answers})
        if not clean:
            return "Add at least one question."
        self.db.save_game(game_id, title, clean)
        return None

    # ---------- live game ----------
    def subscribe(self, fn):
        self.listeners.append(fn)

    def _notify(self, event=None):
        for fn in list(self.listeners):
            fn(event)

    def start(self, game_id):
        self.game = self.db.get_game(game_id)
        self.q = 0
        self.names = ["Team 1", "Team 2"]
        self.scores = [0, 0]
        self.sid = None
        self.phase = "teams"
        self._new_round()
        self._notify()

    def _new_round(self):
        self.revealed = set()
        self.strikes = [0, 0]
        self.control = None
        self.steal_team = None
        self.round_winner = None
        self.pot = 0
        self.show_all = False

    @property
    def question(self):
        return self.game["questions"][self.q]

    @property
    def turn(self):
        if self.phase == "steal":
            return self.steal_team
        if self.phase == "board":
            return self.control
        if self.phase == "round_over":
            return self.round_winner
        return None

    def _save(self, finished=False):
        if self.sid:
            self.db.update_session(self.sid, self.scores[0], self.scores[1], self.q + 1, finished)

    def set_teams(self, a, b):
        self.names = [a.strip() or "Team 1", b.strip() or "Team 2"]
        self.sid = self.db.create_session(self.game["id"], *self.names)
        self.phase = "question"
        self._notify()

    def next(self):
        if self.phase == "question":
            self.phase = "buzzer"
        elif self.phase == "round_over":
            if self.q + 1 < len(self.game["questions"]):
                self.q += 1
                self._new_round()
                self.phase = "question"
            else:
                self.phase = "end"
                self._save(finished=True)
        self._notify()

    def buzzer(self, team):
        self.control = team
        self.phase = "board"
        self._notify()

    def reveal(self, i):
        if self.phase not in ("board", "steal") or i in self.revealed:
            return
        self.revealed.add(i)
        self.pot += self.question["answers"][i][1]
        if self.phase == "steal":
            self._end_round(self.steal_team)
        elif len(self.revealed) == len(self.question["answers"]):
            self._end_round(self.control, "reveal")
        else:
            self._notify("reveal")

    def strike(self):
        if self.phase == "board":
            self.strikes[self.control] += 1
            if self.strikes[self.control] >= 3:
                self.phase = "steal"
                self.steal_team = 1 - self.control
            self._notify("x")
        elif self.phase == "steal":
            self._end_round(self.control, "x")  # steal failed

    def _end_round(self, winner, event=None):
        self.scores[winner] += self.pot
        self.round_winner = winner
        self.show_all = True
        self.phase = "round_over"
        self._save()
        self._notify(event)

    def set_score(self, team, value):
        self.scores[team] = value
        self._save()
        self._notify()
