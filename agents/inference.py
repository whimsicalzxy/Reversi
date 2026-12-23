import torch
import torch.nn as nn
from agents.encoding import encode, encode_move, decode_move
from game.rules import has_move
from agents.model import PolicyValueNet
def predict (model, state) :
    x = encode(state).unsqueeze(0)
    device = next(model.parameters()).device
    x = x.to(device)
    with torch.no_grad():
        p, v = model(x)
    p = p[0]
    moves = has_move(state.board, state.cur_player)
    if not moves:
        raise ValueError("No legal moves")
    for r in range(8):
        for c in range(8):
            if not (r, c) in moves:
                p[encode_move(r, c)] = float("-inf")
    p = torch.softmax(p, dim = 0)
    return p.cpu(), v.item()