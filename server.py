from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
import json
from game.state import GameState
from game.engine import apply_move, pass_turn, get_score

state = GameState()

def get_data():
    black, white = get_score(state.board)
    return {
        "board": state.board,
        "cur": state.cur_player,
        "passes": state.passes,
        "gameover": state.game_over,
        "black": black,
        "white": white
    }

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/api/state":
            return super().do_GET()
        body = json.dumps(get_data()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        global state
        if self.path == "/api/reset":
            state = GameState()
            self.send_response(204)
            self.end_headers()
            return
        
        if self.path != "/api/move":
            self.send_error(404)
            return
        
        size = int(self.headers["Content-Length"])
        raw = self.rfile.read(size)
        text = raw.decode("utf-8")
        move = json.loads(text)
        ok = apply_move(state, move["row"], move["col"])
        if not ok:
            self.send_error(409, "Illegal Move")
            return
        if pass_turn(state):
            pass_turn(state)
        self.send_response(204)
        self.end_headers()
        
if __name__ == "__main__":
    handler = partial (Handler, directory = "web")
    with ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
        server.serve_forever()
