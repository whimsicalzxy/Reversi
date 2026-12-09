from game.rules import get_flips, has_move

def pass_turn (state) :
    if state.game_over or has_move (state.board, state.cur_player) :
        return False
    state.passes += 1
    state.cur_player = -state.cur_player
    if state.passes == 2:
        state.game_over = True
    return True

def apply_move (state, row, col) :
    if state.game_over:
        return False
    cur = state.cur_player
    flips = get_flips (state.board, row, col, cur)
    if not flips:
        return False
    state.board[row][col] = cur
    state.last_move = (row, col)
    state.passes = 0
    for r, c in flips:
        state.board[r][c] = cur
    state.cur_player = -cur
    return True

def get_score (board) :
    black = white = 0
    for row in board:
        black += row.count (1)
        white += row.count (-1)
    return black, white
