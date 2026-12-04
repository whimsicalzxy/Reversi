from game.rules import get_flips
from game.state import GameState


def test_flips_in_all_directions():
    board = [[0] * 8 for _ in range(8)]
    expected = []

    # 在 (3, 3) 周围八个方向各放一枚白棋，再向外放一枚黑棋。
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr, dc) == (0, 0):
                continue
            r, c = 3 + dr, 3 + dc
            board[r][c] = -1
            board[r + dr][c + dc] = 1
            expected.append((r, c))

    assert sorted(get_flips(board, 3, 3, 1)) == sorted(expected)


def test_line_needs_closing_piece():
    board = [[0] * 8 for _ in range(8)]
    board[0][:3] = [-1, -1, -1]

    # 从 (0, 3) 向左，连续三枚白棋直到边界，没有黑棋封口。
    assert get_flips(board, 0, 3, 1) == []

    # 把边缘换成黑棋，现在中间两枚白棋都应翻转。
    board[0][0] = 1
    assert sorted(get_flips(board, 0, 3, 1)) == [(0, 1), (0, 2)]


def test_invalid_positions():
    board = GameState().board
    for r, c in [(-1, 3), (8, 3), (3, -1), (3, 8)]:
        assert get_flips(board, r, c, 1) == []

    # (2, 3) 原本是黑方合法落点，占用后就不能再下。
    board[2][3] = 1
    assert get_flips(board, 2, 3, 1) == []