from game.engine import get_score, apply_move
from game.rules import get_flips, has_move, is_inside
from game.state import GameState

directions = [
    [0, 1], [1, 0], [1, 1],
    [0, -1], [-1, 0], [-1, -1],
    [1, -1], [-1, 1]
]
value_board = [[95, -28, 12, 5, 5, 12, -28, 95],
               [-28, -42, -4, -3, -3, -4, -42, -28],
               [12, -4, 7, 2, 2, 7, -4, 12],
               [5, -3, 2, 1, 1, 2, -3, 5],
               [5, -3, 2, 1, 1, 2, -3, 5],
               [12, -4, 7, 2, 2, 7, -4, 12],
               [-28, -42, -4, -3, -3, -4, -42, -28],
               [95, -28, 12, 5, 5, 12, -28, 95]]

def evaluate (state, player) :
    p = m = f = d = 0
    for r in range(8):
        for c in range(8):
            p += state.board[r][c] * value_board[r][c]
            if not state.board[r][c]:
                continue
            find = 0
            for dr, dc in directions:
                if is_inside(r + dr, c + dc) and not state.board[r + dr][c + dc]:
                    find = 1
                    break
            f += find * state.board[r][c]
    m = len(has_move(state.board, player)) - len(has_move(state.board, -player))
    black, white = get_score(state.board)
    d = black - white
    k = 3 if 64 - black - white < 14 else -1
    return (p - 4 * f + k * d) * player + 10 * m
def terminal_score (state, player) :
    black, white = get_score(state.board)
    if black > white:
        victory = 1
    if black < white:
        victory = -1
    if black == white:
        return 0
    if victory == player:
        return 1000
    else:
        return -1000
