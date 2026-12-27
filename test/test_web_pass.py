import json
import threading
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from database import Database
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import server
from game.state import GameState
from game.rules import has_move


def pending_pass():
    state = GameState()
    rows = [
        ".BWWWWWW",
        "WBBWWWWW",
        "WBBWWBBW",
        "WBWBWWWW",
        "WWBBBBBW",
        "WWWWWBBW",
        "WBWBWWB.",
        "WBBBBBBB",
    ]
    values = {".": 0, "B": 1, "W": -1}
    state.board = [[values[c] for c in row] for row in rows]
    return state


def test_human_pass_waits_and_ai_only_moves_once():
    state = pending_pass()
    original = deepcopy(state.board)
    assert not has_move(state.board, 1)
    assert has_move(state.board, -1)
    server.advance_turn(state, "ai")
    assert state.cur_player == 1 and not state.game_over
    assert state.board == original

    class QuietHandler(server.Handler):
        def log_message(self, *args):
            pass

    with TemporaryDirectory() as tmp, \
         patch.object(server, "database", Database(Path(tmp) / "test.db")), \
         patch.dict(server.games, {}, clear=True), \
         patch("server.choose_move", side_effect=[(0, 0), (6, 7)]) as choose:
        server.database.initialize()
        server.database.register("pass-test")
        room = server.get_room("pass-test", "ai")
        room.state = state
        with ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{httpd.server_port}"

            def request(path, data=None):
                body = json.dumps(data).encode() if data is not None else None
                req = Request(base + path, data=body, headers={"Content-Type": "application/json"})
                try:
                    with urlopen(req, timeout=5) as res:
                        return res.status, res.read()
                except HTTPError as err:
                    return err.code, err.read()

            def get_state():
                return json.loads(request("/api/state?mode=ai&username=pass-test")[1])

            def skip():
                current = get_state()
                return request("/api/pass?mode=ai&username=pass-test", {
                    "game_id": current["game_id"], "revision": current["revision"],
                    "ai_type": "neural", "level": "hard"
                })[0]

            try:
                before = get_state()
                assert before["legal"] == [] and before["cur"] == 1
                assert before == get_state() and choose.call_count == 0
                assert skip() == 204
                after = get_state()
                assert after["cur"] == 1 and after["legal"] == [] and not after["gameover"]
                assert after["last_move"] == [0, 0] and choose.call_count == 1
                assert after == get_state() and choose.call_count == 1
                assert skip() == 204
                assert get_state()["gameover"] and choose.call_count == 2
                assert skip() == 409 and choose.call_count == 2
                assert request("/api/pass?mode=local&username=pass-test", {})[0] == 400
                assert request("/api/reset?mode=ai&username=pass-test", {"game_id": get_state()["game_id"]})[0] == 204
                assert skip() == 409
                assert get_state()["black"] == get_state()["white"] == 2
            finally:
                httpd.shutdown()
                thread.join()


def test_ai_terminal_without_unnecessary_pass_button():
    state = GameState()
    state.board = [[1] * 8 for _ in range(8)]
    server.advance_turn(state, "ai")
    assert state.game_over and state.passes == 2


def test_local_mode_still_passes_automatically():
    state = pending_pass()
    server.advance_turn(state)
    assert state.cur_player == -1 and state.passes == 1 and not state.game_over
