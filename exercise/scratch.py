board = [[0] * 8 for _ in range(8)]
board[3][3] = board[4][4] = -1
board[3][4] = board[4][3] = 1
def is_inside(row, col):
    return 0 <= row < 8 and 0 <= col < 8

directions = [
    [0, 1], [1, 0], [1, 1],
    [0, -1], [-1, 0], [-1, -1],
    [1, -1], [-1, 1]
]
def get_flip_in_directions (board, row, col, dr, dc, player) :
    if not is_inside (row, col) or board[row][col]:
        return []
    flips = []
    r = row + dr
    c = col + dc
    while is_inside (r, c) and board[r][c] == -player:
        flips.append((r, c))
        r += dr
        c += dc
        if is_inside(r, c) and board[r][c] == player:
            return flips
    return []
def get_flips (board, row, col, player) :
    flips = []
    for dr,dc in directions:
        flips.extend(get_flip_in_directions(board, row, col, dr, dc, player))
    return flips
