from game.engine import get_score, apply_move
from game.rules import get_flips
from game.state import GameState

def evaluate (state, player) :
    black, white = get_score(state.board)
    if player == 1:
        return black - white
    if player == -1:
        return white - black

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
        