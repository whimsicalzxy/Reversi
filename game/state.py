def initial_board():
    board = [[0] * 8 for _ in range(8)]
    board[3][3] = board[4][4] = -1
    board[3][4] = board[4][3] = 1
    return board

class GameState:
    def __init__(self):
        self.board = initial_board()
        self.cur_player = 1
        self.passes = 0
        self.game_over = False
        self.last_move = None
