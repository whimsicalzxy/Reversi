from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "data" / "reversi.db"
AI_TYPES = ("traditional", "neural")
LEVELS = ("easy", "normal", "hard")


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as conn, conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS matches (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL REFERENCES users(username),
                    ai_type TEXT NOT NULL CHECK(ai_type IN ('traditional', 'neural')),
                    level TEXT NOT NULL CHECK(level IN ('easy', 'normal', 'hard')),
                    black_score INTEGER NOT NULL CHECK(black_score BETWEEN 0 AND 64),
                    white_score INTEGER NOT NULL CHECK(white_score BETWEEN 0 AND 64),
                    result TEXT NOT NULL CHECK(result IN ('win', 'draw', 'loss')),
                    finished_at TEXT NOT NULL,
                    duration_seconds INTEGER NOT NULL CHECK(duration_seconds >= 0),
                    CHECK(black_score + white_score <= 64)
                );
                CREATE INDEX IF NOT EXISTS matches_user_time
                    ON matches(username, finished_at DESC);
            """)

    def register(self, username):
        with closing(self.connect()) as conn, conn:
            return conn.execute(
                "INSERT INTO users(username, created_at) VALUES(?, ?) "
                "ON CONFLICT(username) DO NOTHING", (username, now_iso())
            ).rowcount == 1

    def user_exists(self, username):
        with closing(self.connect()) as conn:
            return conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone() is not None

    def record_match(self, match_id, username, ai_type, level, black, white, duration_seconds):
        result = "win" if black > white else "loss" if black < white else "draw"
        with closing(self.connect()) as conn, conn:
            conn.execute("""
                INSERT INTO matches
                    (id, username, ai_type, level, black_score, white_score,
                     result, finished_at, duration_seconds)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO NOTHING
            """, (match_id, username, ai_type, level, black, white, result,
                  now_iso(), max(0, int(duration_seconds))))

    def history(self, username):
        with closing(self.connect()) as conn:
            records = [dict(row) for row in conn.execute("""
                SELECT id, ai_type, level, black_score, white_score, result,
                       finished_at, duration_seconds
                FROM matches WHERE username = ?
                ORDER BY finished_at DESC, rowid DESC
            """, (username,))]
        total = {"games": 0, "wins": 0, "draws": 0, "losses": 0}
        groups = {(ai, level): {"ai_type": ai, "level": level, **total}
                  for ai in AI_TYPES for level in LEVELS}
        for record in records:
            key = {"win": "wins", "draw": "draws", "loss": "losses"}[record["result"]]
            group = groups[(record["ai_type"], record["level"])]
            for counters in (total, group):
                counters["games"] += 1
                counters[key] += 1
        for counters in (total, *groups.values()):
            counters["win_rate"] = counters["wins"] / counters["games"] if counters["games"] else 0
        return {"username": username, "total": total, "groups": list(groups.values()),
                "matches": records}
