from game.engine import get_score, apply_move, pass_turn
from game.rules import has_move
from game.state import GameState
from agents.heuristic import evaluate, terminal_score, value_board
from copy import deepcopy

def after_move (state, row, col) :
    son_state = deepcopy(state)
    apply_move(son_state, row, col)
    return son_state

def minimax (state, depth, player) :
    if state.game_over:
        return terminal_score (state, player)
    flips = has_move(state.board, state.cur_player)
    if not flips:
        son_state = deepcopy(state)
        pass_turn(son_state)
        return minimax (son_state, depth, player)
    if depth == 0:
        return evaluate (state, player)
    if state.cur_player == player:
        best_score = float("-inf")
    else:
        best_score = float("inf")
    for r, c in flips:
        score = minimax (after_move (state, r, c), depth - 1, player)
        if state.cur_player == player:
            best_score = max (best_score, score)
        else:
            best_score = min (best_score, score)
    return best_score

def alpha_beta (state, depth, player, alpha, beta):
    if state.game_over:
        return terminal_score (state, player)
    flips = has_move(state.board, state.cur_player)
    if not flips:
        son_state = deepcopy(state)
        pass_turn(son_state)
        return alpha_beta (son_state, depth, player, alpha, beta)
    if depth == 0:
        return evaluate (state, player)
    # Explore high-value positions first to improve pruning.
    flips.sort(key = lambda move: value_board[move[0]][move[1]], reverse = True)
    if state.cur_player == player:
        best_score = float("-inf")
    else:
        best_score = float("inf")
    for r, c in flips:
        score = alpha_beta (after_move (state, r, c), depth - 1, player, alpha, beta)
        
        if state.cur_player == player:
            best_score = max (best_score, score)
            if beta <= best_score:
                return best_score
            if alpha < best_score:
                alpha = best_score
        else:
            best_score = min (best_score, score)
            if alpha >= best_score:
                return best_score
            if beta > best_score:
                beta = best_score
    return best_score

def best_move (state, depth) :
    if state.game_over:
        return None
    flips = has_move(state.board, state.cur_player)
    best_score = float("-inf")
    move = None
    for r, c in flips:
        # Reuse the best score of previous root moves as the lower bound.
        score = alpha_beta(after_move(state, r, c), depth - 1, state.cur_player, best_score, float("inf"))
        if best_score < score:
            move = r, c
            best_score = score
    return move
