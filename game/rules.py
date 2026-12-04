def is_inside(row, col):
    return 0 <= row < 8 and 0 <= col < 8

directions = [
    [0, 1], [1, 0], [1, 1],
    [0, -1], [-1, 0], [-1, -1],
    [1, -1], [-1, 1]
]
def get_flips_in_directions (board, row, col, dr, dc, player) :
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
        flips.extend(get_flips_in_directions(board, row, col, dr, dc, player))
    return flips

def has_move(board, player) :
    for r in range(8) :
        for c in range(8) :
            flips =  get_flips(board, r, c, player)
            if flips:
                return True
    return False