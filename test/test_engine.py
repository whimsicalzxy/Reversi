from game.engine import apply_move, get_score, pass_turn
from game.state import GameState

def test_first_move():
    state = GameState()
    assert get_score(state.board) == (2, 2)
    assert apply_move(state, 2, 3)
    assert get_score(state.board) == (4, 1)
    assert state.cur_player == -1

def test_invalid_move():
    state = GameState()
    before = [row[:] for row in state.board]

    assert not apply_move(state, 0, 0)
    assert state.board == before
    assert state.cur_player == 1
    assert state.passes == 0


def test_two_passes_end_game():
    state = GameState()
    state.board = [[1] * 8 for _ in range(8)]

    assert pass_turn(state)
    assert state.passes == 1
    assert state.cur_player == -1
    assert not state.game_over

    assert pass_turn(state)
    assert state.passes == 2
    assert state.cur_player == 1
    assert state.game_over

    assert not pass_turn(state)
    assert state.passes == 2
    assert state.cur_player == 1


def test_pass_then_move():
    state = GameState()
    state.board = [[0] * 8 for _ in range(8)]
    state.board[0][:2] = [-1, 1]

    # 第一行以「白 黑 空」开头。黑方无棋可走，白方能下 (0, 2)。
    assert pass_turn(state)
    assert state.cur_player == -1
    assert state.passes == 1

    # 白方有合法落点，不能跳过。
    assert not pass_turn(state)
    assert state.cur_player == -1
    assert state.passes == 1

    assert apply_move(state, 0, 2)
    assert state.board[0][:3] == [-1, -1, -1]
    assert state.passes == 0
    assert state.cur_player == 1


def test_move_after_game_over():
    state = GameState()
    state.game_over = True
    before = [row[:] for row in state.board]

    # (2, 3) 在开局本来合法，因此能单独检验终局标记是否生效。
    assert not apply_move(state, 2, 3)
    assert state.board == before
    assert state.cur_player == 1