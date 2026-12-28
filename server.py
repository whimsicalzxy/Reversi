from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from copy import deepcopy
from functools import partial
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
import json
import sqlite3
import time
import unicodedata

from agents.ai import depths, ai_types, choose_move
from database import Database
from game.state import GameState
from game.rules import get_flips, has_move
from game.engine import apply_move, pass_turn, get_score


database = Database()
games = {}
games_lock = Lock()


class GameRoom:
    def __init__(self):
        self.lock = Lock()
        self.reset()

    def reset(self):
        self.state = GameState()
        self.game_id = uuid4().hex
        self.revision = 0
        self.ai_type = None
        self.level = None
        self.started_at = None
        self.previous = None

    def data(self):
        return {
            **get_data(self.state),
            "game_id": self.game_id,
            "revision": self.revision,
            "ai_type": self.ai_type,
            "level": self.level,
            "can_undo": self.previous is not None and not self.state.game_over,
        }


def get_room(username, mode):
    with games_lock:
        if username not in games:
            games[username] = {"local": GameRoom(), "ai": GameRoom()}
        return games[username][mode]


def normalize_username(value):
    if not isinstance(value, str):
        raise ValueError("Invalid username")
    username = unicodedata.normalize("NFC", value.strip())
    if not 1 <= len(username) <= 24 or any(unicodedata.category(c).startswith("C") for c in username):
        raise ValueError("Invalid username")
    return username


def get_data(state):
    black, white = get_score(state.board)
    legal = []
    flips = {}
    if not state.game_over:
        for row in range(8):
            for col in range(8):
                captured = get_flips(state.board, row, col, state.cur_player)
                if captured:
                    legal.append((row, col))
                    flips[f"{row},{col}"] = captured
    return {
        "board": state.board,
        "cur": state.cur_player,
        "passes": state.passes,
        "gameover": state.game_over,
        "last_move": state.last_move,
        "black": black,
        "white": white,
        "legal": legal,
        "flips": flips,
    }


def advance_turn(state, mode="local"):
    # In AI games leave a forced human pass pending unless both sides are stuck.
    if mode == "ai" and state.cur_player == 1:
        if not has_move(state.board, 1) and not has_move(state.board, -1):
            pass_turn(state)
            pass_turn(state)
        return
    if pass_turn(state):
        pass_turn(state)


def play_computer(state, level, ai_type="traditional"):
    if state.game_over or state.cur_player != -1:
        return True
    # At most one computer move per request; a human pass requires a new request.
    if not has_move(state.board, -1):
        advance_turn(state, "ai")
        return True
    move = choose_move(state, level, ai_type)
    if move is None or not apply_move(state, *move):
        return False
    advance_turn(state, "ai")
    return True


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".css": "text/css", ".js": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def no_content(self):
        self.send_response(204)
        self.end_headers()

    def read_json(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 4096:
            raise ValueError("Invalid data length")
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError("Invalid data")
        return data

    def get_username(self, query):
        try:
            username = normalize_username(query.get("username", [None])[0])
        except ValueError:
            self.send_error(401, "Login required")
            return None
        if not database.user_exists(username):
            self.send_error(401, "Login required")
            return None
        return username

    def get_mode(self, query):
        mode = query.get("mode", ["local"])[0]
        if mode not in ("local", "ai"):
            self.send_error(400, "Unknown game mode")
            return None
        return mode

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path not in ("/api/state", "/api/history"):
            return super().do_GET()
        query = parse_qs(url.query, keep_blank_values=True)
        try:
            username = self.get_username(query)
            if username is None:
                return
            if url.path == "/api/history":
                self.send_json(database.history(username))
                return
            mode = self.get_mode(query)
            if mode is None:
                return
            room = get_room(username, mode)
            with room.lock:
                data = room.data()
            self.send_json(data)
        except sqlite3.Error:
            self.send_error(500, "Database unavailable")

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path not in ("/api/login", "/api/register", "/api/reset", "/api/move", "/api/pass", "/api/undo"):
            self.send_error(404)
            return
        try:
            payload = self.read_json()
        except (ValueError, TypeError, UnicodeError):
            self.send_error(400, "Invalid request data")
            return

        try:
            if url.path in ("/api/login", "/api/register"):
                try:
                    username = normalize_username(payload.get("username"))
                except ValueError:
                    self.send_error(400, "Invalid username")
                    return
                if url.path == "/api/register":
                    if not database.register(username):
                        self.send_error(409, "ID already registered")
                        return
                    self.send_json({"username": username}, 201)
                    return
                if not database.user_exists(username):
                    self.send_error(404, "ID not registered")
                    return
                self.send_json({"username": username})
                return

            query = parse_qs(url.query, keep_blank_values=True)
            username = self.get_username(query)
            if username is None:
                return
            mode = self.get_mode(query)
            if mode is None:
                return
            room = get_room(username, mode)
            self.handle_game(room, username, mode, url.path, payload)
        except sqlite3.Error:
            self.send_error(500, "Database unavailable")

    def handle_game(self, room, username, mode, path, payload):
        game_id = payload.get("game_id")
        if path == "/api/reset":
            with room.lock:
                if game_id != room.game_id:
                    self.send_error(409, "Game changed")
                    return
                room.reset()
            self.no_content()
            return

        if path == "/api/undo":
            with room.lock:
                revision = payload.get("revision")
                if (game_id != room.game_id or type(revision) is not int
                        or revision != room.revision or room.previous is None
                        or room.state.game_over):
                    self.send_error(409, "Undo is not available")
                    return
                room.state, room.ai_type, room.level, room.started_at = room.previous
                room.previous = None
                room.revision += 1
            self.no_content()
            return

        is_pass = path == "/api/pass"
        if is_pass and mode != "ai":
            self.send_error(400, "Manual pass is only available in AI mode")
            return
        if not is_pass:
            row, col = payload.get("row"), payload.get("col")
            if type(row) is not int or type(col) is not int:
                self.send_error(400, "Invalid move data")
                return

        level = payload.get("level", "normal")
        ai_type = payload.get("ai_type", "traditional")
        if mode == "ai":
            if not isinstance(level, str) or level not in depths:
                self.send_error(400, "Unknown difficulty")
                return
            if not isinstance(ai_type, str) or ai_type not in ai_types:
                self.send_error(400, "Unknown AI type")
                return

        with room.lock:
            original = room.state
            revision = payload.get("revision")
            if (game_id != room.game_id or type(revision) is not int
                    or revision != room.revision):
                self.send_error(409, "Game changed")
                return
            if mode == "ai" and room.ai_type is not None:
                if (ai_type, level) != (room.ai_type, room.level):
                    self.send_error(409, "AI settings locked for this game")
                    return
            started_at = room.started_at if room.started_at is not None else time.monotonic()

        state = deepcopy(original)
        if is_pass:
            if state.game_over or state.cur_player != 1 or not pass_turn(state):
                self.send_error(409, "Human pass is not allowed")
                return
            advance_turn(state, "ai")
        else:
            if (mode == "ai" and state.cur_player != 1) or not apply_move(state, row, col):
                self.send_error(409, "Illegal Move")
                return
            advance_turn(state, mode)

        if mode == "ai":
            try:
                if not play_computer(state, level, ai_type):
                    self.send_error(500, "Computer could not play a legal move")
                    return
            except (ImportError, FileNotFoundError):
                self.send_error(503, "Neural AI requires PyTorch and its model checkpoint")
                return

        # Revalidate after search; reset or a concurrent action may have won the race.
        with room.lock:
            if room.state is not original or room.game_id != game_id or room.revision != revision:
                self.send_error(409, "Game changed")
                return
            if mode == "ai" and state.game_over:
                black, white = get_score(state.board)
                database.record_match(game_id, username, ai_type, level, black, white,
                                      time.monotonic() - started_at)
            room.previous = None if state.game_over else (
                original, room.ai_type, room.level, room.started_at
            )
            room.state = state
            room.revision += 1
            room.started_at = started_at
            if mode == "ai":
                room.ai_type, room.level = ai_type, level
        self.no_content()


if __name__ == "__main__":
    database.initialize()
    handler = partial(Handler, directory=Path(__file__).resolve().parent / "web")
    with ThreadingHTTPServer(("0.0.0.0", 8000), handler) as server:
        server.serve_forever()
