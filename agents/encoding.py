import torch
from game.rules import has_move
def encode(state):
    tensor = torch.zeros((3, 8, 8), dtype = torch.float32)
    for r in range(8):
        for c in range(8):
            if state.board[r][c] == state.cur_player:
                tensor[0, r, c] = 1
            elif state.board[r][c] == -state.cur_player:
                tensor[1, r, c] = 1
    moves = has_move(state.board, state.cur_player)
    for r, c in moves:
        tensor[2, r, c] = 1
    return tensor
def encode_move(row, col):
    return row * 8 + col
def decode_move(action):
    return action // 8, action % 8