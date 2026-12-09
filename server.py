from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from copy import deepcopy
from functools import partial
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit
import json
from agents.ai import depths, traditional_ai_choose_move
from game.state import GameState
from game.rules import get_flips
from game.engine import apply_move, pass_turn, get_score

games = {"local": GameState(), "ai": GameState()}
game_locks = {mode: Lock() for mode in games}
game_ids = dict.fromkeys(games, 0)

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

def advance_turn(state):
    if pass_turn(state):
        pass_turn(state)


def play_computer(state, level):
    while not state.game_over and state.cur_player == -1:
        move = traditional_ai_choose_move(state, level)
        if move is None or not apply_move(state, *move):
            return False
        advance_turn(state)
    return True


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".css": "text/css", ".js": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def get_mode(self, query):
        mode = parse_qs(query, keep_blank_values=True).get("mode", ["local"])[0]
        if mode not in games:
            self.send_error(400, "Unknown game mode")
            return None
        return mode

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/api/state":
            return super().do_GET()
        mode = self.get_mode(url.query)
        if mode is None:
            return
        with game_locks[mode]:
            data = get_data(games[mode])
            data["game_id"] = game_ids[mode]
            body = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        url = urlsplit(self.path)
        if url.path not in ("/api/reset", "/api/move"):
            self.send_error(404)
            return
        mode = self.get_mode(url.query)
        if mode is None:
            return
        if url.path == "/api/reset":
            with game_locks[mode]:
                games[mode] = GameState()
                game_ids[mode] += 1
            self.send_response(204)
            self.end_headers()
            return

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0:
                raise ValueError
            move = json.loads(self.rfile.read(size))
            row, col = move["row"], move["col"]
            if type(row) is not int or type(col) is not int:
                raise ValueError
        except (ValueError, TypeError, KeyError):
            self.send_error(400, "Invalid move data")
            return

        level = move.get("level", "normal")
        if mode == "ai" and (not isinstance(level, str) or level not in depths):
            self.send_error(400, "Unknown difficulty")
            return

        with game_locks[mode]:
            original = games[mode]
            current_game = game_ids[mode]
        if move.get("game_id", current_game) != current_game:
            self.send_error(409, "Game changed")
            return
        state = deepcopy(original)
        if (mode == "ai" and state.cur_player != 1) or not apply_move(state, row, col):
            self.send_error(409, "Illegal Move")
            return
        advance_turn(state)
        if mode == "ai" and not play_computer(state, level):
            self.send_error(500, "Computer could not play a legal move")
            return
        # A reset or another accepted move may have replaced the board during search.
        with game_locks[mode]:
            unchanged = games[mode] is original
            if unchanged:
                games[mode] = state
        if not unchanged:
            self.send_error(409, "Game changed")
            return
        self.send_response(204)
        self.end_headers()
        
if __name__ == "__main__":
    handler = partial(Handler, directory=Path(__file__).resolve().parent / "web")
    with ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
        server.serve_forever()
