from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
import json
from game.state import GameState
state = GameState()
def get_data():
    return {
        "board": state.board,
        "cur": state.cur_player,
        "passes": state.passes,
        "gameover": state.game_over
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
if __name__ == "__main__":
    handler = partial (Handler, directory = "web")
    with ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
        server.serve_forever()