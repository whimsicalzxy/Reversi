from copy import deepcopy
from random import Random

from agents.minimax import after_move, alpha_beta, best_move, minimax
from game.engine import apply_move, pass_turn
from game.rules import has_move
from game.state import GameState


def sample_states():
    rng = Random(20261229)
    states = [GameState()]
    for steps in (8, 18, 28, 38, 48):
        state = GameState()
        played = 0
        while played < steps and not state.game_over:
            moves = has_move(state.board, state.cur_player)
            if moves:
                apply_move(state, *rng.choice(moves))
                played += 1
            else:
                pass_turn(state)
        if not state.game_over and has_move(state.board, state.cur_player):
            states.append(state)
    return states


def test_alpha_beta_matches_minimax():
    for state in sample_states():
        for player in (state.cur_player, -state.cur_player):
            assert alpha_beta(state, 2, player, float("-inf"), float("inf")) == minimax(state, 2, player)


def test_best_move_matches_minimax_and_preserves_root_order():
    for state in sample_states():
        before = deepcopy(state.__dict__)
        moves = has_move(state.board, state.cur_player)
        expected = max(moves, key=lambda move: minimax(after_move(state, *move), 2, state.cur_player))
        assert best_move(state, 3) == expected
        assert state.__dict__ == before


def test_pass_and_terminal_scores():
    state = GameState()
    state.board = [[0] * 8 for _ in range(8)]
    state.board[0][:2] = [-1, 1]
    assert not has_move(state.board, state.cur_player)
    assert best_move(state, 3) is None
    assert alpha_beta(state, 3, 1, float("-inf"), float("inf")) == minimax(state, 3, 1)
    state.board = [[1] * 8 for _ in range(8)]
    pass_turn(state)
    pass_turn(state)
    assert best_move(state, 3) is None
    assert alpha_beta(state, 3, 1, float("-inf"), float("inf")) == 1000
