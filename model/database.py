"""MODEL: connects to MySQL, creates the schema, and does all reading/writing."""
import configparser
import os
import mysql.connector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS game (
        game_id     INT AUTO_INCREMENT PRIMARY KEY,
        title       VARCHAR(100) NOT NULL UNIQUE,
        created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS question (
        game_id        INT NOT NULL,
        question_id    INT NOT NULL,
        question_text  VARCHAR(255) NOT NULL,
        PRIMARY KEY (game_id, question_id),
        FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS answer (
        game_id      INT NOT NULL,
        question_id  INT NOT NULL,
        answer_id    INT NOT NULL,
        answer_text  VARCHAR(100) NOT NULL,
        score        INT NOT NULL,
        PRIMARY KEY (game_id, question_id, answer_id),
        FOREIGN KEY (game_id, question_id)
            REFERENCES question(game_id, question_id) ON DELETE CASCADE,
        CHECK (answer_id BETWEEN 1 AND 10),
        CHECK (score BETWEEN 1 AND 100)
    )""",
    """CREATE TABLE IF NOT EXISTS game_session (
        session_id           INT AUTO_INCREMENT PRIMARY KEY,
        game_id              INT NOT NULL,
        team1_name           VARCHAR(50) NOT NULL,
        team2_name           VARCHAR(50) NOT NULL,
        team1_score          INT NOT NULL DEFAULT 0,
        team2_score          INT NOT NULL DEFAULT 0,
        current_question_id  INT NOT NULL DEFAULT 1,
        status               ENUM('in_progress','finished') NOT NULL DEFAULT 'in_progress',
        started_at           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        finished_at          DATETIME NULL,
        FOREIGN KEY (game_id) REFERENCES game(game_id) ON DELETE CASCADE
    )""",
]


class Database:
    def __init__(self):
        path = os.path.join(ROOT, "config.ini")
        if not os.path.exists(path):
            raise FileNotFoundError(
                "config.ini not found.\nCopy config.example.ini to config.ini "
                "and fill in your MySQL username and password.")
        cfg = configparser.ConfigParser()
        cfg.read(path)
        c = cfg["mysql"]
        self.conn = mysql.connector.connect(
            host=c.get("host", "localhost"), port=c.getint("port", 3306),
            user=c["user"], password=c["password"])
        name = c.get("database", "family_feud")
        cur = self.conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}`")
        cur.execute(f"USE `{name}`")
        for stmt in SCHEMA:
            cur.execute(stmt)
        self.conn.commit()
        cur.close()

    def _all(self, sql, args=()):
        cur = self.conn.cursor()
        cur.execute(sql, args)
        rows = cur.fetchall()
        cur.close()
        return rows

    def _run(self, sql, args=()):
        cur = self.conn.cursor()
        cur.execute(sql, args)
        self.conn.commit()
        last = cur.lastrowid
        cur.close()
        return last

    # ---- games ----
    def list_games(self):
        return self._all("SELECT game_id, title, created_at FROM game ORDER BY created_at DESC, game_id DESC")

    def title_taken(self, title, exclude_id=None):
        rows = self._all("SELECT game_id FROM game WHERE title=%s", (title,))
        return any(r[0] != exclude_id for r in rows)

    def get_game(self, game_id):
        title = self._all("SELECT title FROM game WHERE game_id=%s", (game_id,))[0][0]
        questions = []
        for qid, text in self._all(
                "SELECT question_id, question_text FROM question WHERE game_id=%s ORDER BY question_id", (game_id,)):
            ans = self._all(
                "SELECT answer_text, score FROM answer WHERE game_id=%s AND question_id=%s ORDER BY answer_id",
                (game_id, qid))
            questions.append({"text": text, "answers": [(a, s) for a, s in ans]})
        return {"id": game_id, "title": title, "questions": questions}

    def save_game(self, game_id, title, questions):
        """Insert a new game (game_id None) or replace an existing one."""
        cur = self.conn.cursor()
        try:
            if game_id is None:
                cur.execute("INSERT INTO game (title) VALUES (%s)", (title,))
                game_id = cur.lastrowid
            else:
                cur.execute("UPDATE game SET title=%s WHERE game_id=%s", (title, game_id))
                cur.execute("DELETE FROM question WHERE game_id=%s", (game_id,))
            for qi, q in enumerate(questions, 1):
                cur.execute("INSERT INTO question VALUES (%s,%s,%s)", (game_id, qi, q["text"]))
                for ai, (text, score) in enumerate(q["answers"], 1):
                    cur.execute("INSERT INTO answer VALUES (%s,%s,%s,%s,%s)", (game_id, qi, ai, text, score))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        finally:
            cur.close()
        return game_id

    def delete_game(self, game_id):
        self._run("DELETE FROM game WHERE game_id=%s", (game_id,))

    # ---- play sessions ----
    def create_session(self, game_id, team1, team2):
        return self._run("INSERT INTO game_session (game_id, team1_name, team2_name) VALUES (%s,%s,%s)",
                         (game_id, team1, team2))

    def update_session(self, session_id, s1, s2, question_id, finished=False):
        self._run("""UPDATE game_session SET team1_score=%s, team2_score=%s, current_question_id=%s,
                     status=%s, finished_at=IF(%s, NOW(), NULL) WHERE session_id=%s""",
                  (s1, s2, question_id, "finished" if finished else "in_progress", finished, session_id))
