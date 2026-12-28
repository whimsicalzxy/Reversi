import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import server
from database import Database
from game.state import GameState
from game.rules import has_move


@contextmanager
def running_server():
    class QuietHandler(server.Handler):
        def log_message(self, *args):
            pass

    with TemporaryDirectory() as tmp, \
         patch.object(server, "database", Database(Path(tmp) / "test.db")), \
         patch.dict(server.games, {}, clear=True):
        server.database.initialize()
        with ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{httpd.server_port}"

            def request(path, username=None, mode=None, payload=None):
                query = {}
                if username is not None:
                    query["username"] = username
                if mode is not None:
                    query["mode"] = mode
                url = base + path + ("?" + urlencode(query) if query else "")
                body = None if payload is None else json.dumps(payload).encode()
                req = Request(url, data=body, headers={"Content-Type": "application/json"})
                try:
                    with urlopen(req, timeout=10) as res:
                        data = res.read()
                        return res.status, json.loads(data) if data else None
                except HTTPError as err:
                    return err.code, None

            try:
                yield request
            finally:
                httpd.shutdown()
                thread.join()


def login(request, username):
    return request("/api/login", payload={"username": username})


def register(request, username):
    return request("/api/register", payload={"username": username})


def state(request, username, mode="ai"):
    code, data = request("/api/state", username, mode)
    assert code == 200
    return data


def move(request, username, current, mode="ai", ai_type="traditional", level="normal"):
    row, col = current["legal"][0]
    return request("/api/move", username, mode, {
        "game_id": current["game_id"], "revision": current["revision"],
        "row": row, "col": col, "ai_type": ai_type, "level": level,
    })[0]


def reset(request, username, current, mode="ai"):
    return request("/api/reset", username, mode, {"game_id": current["game_id"]})[0]


def skip(request, username, current, ai_type="traditional", level="normal"):
    return request("/api/pass", username, "ai", {
        "game_id": current["game_id"], "revision": current["revision"],
        "ai_type": ai_type, "level": level,
    })[0]


def history(request, username):
    code, data = request("/api/history", username)
    assert code == 200
    return data


def endgame():
    s = GameState()
    values = {".": 0, "B": 1, "W": -1}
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
    s.board = [[values[c] for c in row] for row in rows]
    return s


def test_login_and_user_isolation():
    with running_server() as request:
        assert request("/api/state", "unknown", "local")[0] == 401
        assert request("/api/history")[0] == 401
        assert login(request, "   ")[0] == 400
        assert login(request, "x" * 25)[0] == 400
        assert login(request, "bad\x00name")[0] == 400
        assert login(request, "潮人A")[0] == 404
        assert not server.database.user_exists("潮人A")
        assert register(request, "   ")[0] == 400
        assert register(request, "x" * 25)[0] == 400
        assert register(request, "bad\x00name")[0] == 400
        assert register(request, "  潮人A  ") == (201, {"username": "潮人A"})
        assert register(request, "潮人A")[0] == 409
        assert login(request, "  潮人A  ") == (200, {"username": "潮人A"})
        assert register(request, "O'Neil")[0] == 201
        assert login(request, "O'Neil")[0] == 200
        a, b = state(request, "潮人A", "local"), state(request, "O'Neil", "local")
        assert a["game_id"] != b["game_id"]
        assert move(request, "潮人A", a, "local") == 204
        after = state(request, "潮人A", "local")
        assert (after["black"], after["white"]) == (4, 1)
        assert state(request, "O'Neil", "local") == b
        assert state(request, "潮人A", "ai")["black"] == 2
        assert login(request, "潮人A")[0] == 200
        assert register(request, "潮人A")[0] == 409
        assert state(request, "潮人A", "local") == after
        assert move(request, "潮人A", a, "local") == 409
        assert reset(request, "O'Neil", after, "local") == 409
        assert history(request, "潮人A")["total"]["games"] == 0


def test_ai_settings_lock_reset_and_stale_actions():
    with running_server() as request, patch("server.choose_move",
            side_effect=lambda s, *_: has_move(s.board, s.cur_player)[0]):
        assert register(request, "A")[0] == 201
        assert register(request, "B")[0] == 201
        first = state(request, "A")
        assert first["ai_type"] is None
        assert move(request, "A", first, ai_type="neural", level="easy") == 204
        active = state(request, "A")
        assert (active["ai_type"], active["level"]) == ("neural", "easy")
        assert state(request, "B")["ai_type"] is None
        assert move(request, "A", active, ai_type="traditional", level="easy") == 409
        assert move(request, "A", active, ai_type="neural", level="hard") == 409
        assert move(request, "A", first, ai_type="neural", level="easy") == 409
        assert state(request, "A") == active
        assert reset(request, "A", active) == 204
        fresh = state(request, "A")
        assert fresh["ai_type"] is None and fresh["game_id"] != active["game_id"]
        assert history(request, "A")["total"]["games"] == 0
        assert skip(request, "A", active) == 409
        assert move(request, "A", fresh, ai_type="traditional", level="hard") == 204


def test_history_completed_matches_statistics_and_persistence():
    with running_server() as request:
        assert register(request, "A")[0] == 201
        assert register(request, "B")[0] == 201
        room = server.get_room("A", "ai")
        for ai_type in ("traditional", "neural"):
            for level in ("easy", "normal", "hard"):
                with room.lock:
                    room.reset()
                    room.state = endgame()
                with patch("server.choose_move", side_effect=[(0, 0), (6, 7)]) as choose:
                    first = state(request, "A")
                    assert skip(request, "A", first, ai_type, level) == 204
                    assert choose.call_count == 1
                    pending = state(request, "A")
                    assert pending["gameover"] is False and not pending["legal"]
                    assert skip(request, "A", pending, ai_type, level) == 204
                    assert choose.call_count == 2
                    final = state(request, "A")
                    assert final["gameover"] and (final["black"], final["white"]) == (22, 42)
                    assert not final["can_undo"]
                    assert request("/api/undo", "A", "ai", {
                        "game_id": final["game_id"], "revision": final["revision"],
                    })[0] == 409
                    assert skip(request, "A", pending, ai_type, level) == 409
                    assert skip(request, "A", final, ai_type, level) == 409
                    assert reset(request, "A", final) == 204
        data = history(request, "A")
        assert data["total"] == {"games": 6, "wins": 0, "draws": 0, "losses": 6, "win_rate": 0}
        assert len(data["groups"]) == 6 and all(g["games"] == 1 and g["losses"] == 1 for g in data["groups"])
        assert len(data["matches"]) == 6 and len({r["id"] for r in data["matches"]}) == 6
        assert all(r["black_score"] == 22 and r["white_score"] == 42 for r in data["matches"])
        assert history(request, "B")["total"]["games"] == 0
        assert len(history(request, "B")["groups"]) == 6
        db = Database(server.database.path)
        assert db.history("A") == data
        db.record_match("win", "A", "neural", "easy", 35, 29, 12)
        db.record_match("draw", "A", "neural", "easy", 32, 32, 15)
        db.record_match("draw", "A", "neural", "easy", 32, 32, 15)
        data = db.history("A")
        assert data["total"] == {"games": 8, "wins": 1, "draws": 1, "losses": 6, "win_rate": 0.125}
        group = next(g for g in data["groups"] if g["ai_type"]=="neural" and g["level"]=="easy")
        assert (group["wins"], group["draws"], group["losses"], group["win_rate"]) == (1, 1, 1, 1/3)
        assert data["matches"][0]["id"] == "draw"


def test_reset_during_search_prevents_late_history():
    with running_server() as request:
        assert register(request, "A")[0] == 201
        assert register(request, "B")[0] == 201
        room = server.get_room("A", "ai")
        with room.lock:
            room.state = endgame()
            assert server.pass_turn(room.state)
            server.advance_turn(room.state, "ai")
            assert server.apply_move(room.state, 0, 0)
            server.advance_turn(room.state, "ai")
        pending = state(request, "A")
        ready, release = threading.Event(), threading.Event()

        def slow_choose(*_):
            ready.set()
            assert release.wait(5)
            return (6, 7)

        with patch("server.choose_move", side_effect=slow_choose), ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(skip, request, "A", pending)
            try:
                assert ready.wait(5)
                other = state(request, "B", "local")
                assert move(request, "B", other, "local") == 204
                assert reset(request, "A", pending) == 204
            finally:
                release.set()
            assert future.result(timeout=5) == 409
        assert history(request, "A")["total"]["games"] == 0
        assert state(request, "A")["black"] == state(request, "A")["white"] == 2


def test_completed_local_game_not_recorded():
    with running_server() as request:
        assert register(request, "A")[0] == 201
        room = server.get_room("A", "local")
        with room.lock:
            room.state = endgame()
            assert server.pass_turn(room.state)
            assert server.apply_move(room.state, 0, 0)
            server.advance_turn(room.state, "local")
        current = state(request, "A", "local")
        assert current["cur"] == -1
        assert move(request, "A", current, "local") == 204
        assert state(request, "A", "local")["gameover"]
        assert history(request, "A")["total"]["games"] == 0


def test_undo_restores_one_turn_only():
    with running_server() as request, patch("server.choose_move",
            side_effect=lambda s, *_: has_move(s.board, s.cur_player)[0]):
        assert register(request, "A")[0] == 201
        assert register(request, "B")[0] == 201
        for mode in ("local", "ai"):
            def undo(current):
                return request("/api/undo", "A", mode, {
                    "game_id": current["game_id"], "revision": current["revision"],
                })[0]

            opening = state(request, "A", mode)
            assert not opening["can_undo"] and undo(opening) == 409
            assert move(request, "A", opening, mode) == 204
            first = state(request, "A", mode)
            assert first["can_undo"]
            assert move(request, "A", first, mode) == 204
            second = state(request, "A", mode)
            assert undo(first) == 409
            assert undo(second) == 204
            restored = state(request, "A", mode)
            assert restored == {**first, "revision": second["revision"] + 1, "can_undo": False}
            assert undo(restored) == 409
            assert not state(request, "B", mode)["can_undo"]
            assert move(request, "A", restored, mode) == 204
            assert state(request, "A", mode)["can_undo"]
            assert reset(request, "A", state(request, "A", mode), mode) == 204
            assert not state(request, "A", mode)["can_undo"]
            fresh = state(request, "A", mode)
            assert move(request, "A", fresh, mode) == 204
            assert undo(state(request, "A", mode)) == 204
            assert state(request, "A", mode) == {**fresh, "revision": 2}
