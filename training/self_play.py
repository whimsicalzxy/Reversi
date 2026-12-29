import torch
from agents.encoding import encode_move, decode_move
from game.state import GameState
from game.engine import pass_turn, apply_move, get_score
from game.rules import has_move
from agents.mcts import search
from agents.encoding import encode

def root_to_pi (root, tau = 1.0) :
    tensor = torch.zeros(64, dtype=torch.float32)
    if not root.children:
        raise ValueError("No moves")
    if None in root.children:
        raise ValueError("Pass")
    total_n = denominator = max_n = 0
    for move, edge in root.children.items():
        total_n += edge.n
        if edge.n > max_n:
            max_n = edge.n
            max_index = move
    if total_n == 0:
        raise ValueError("Not explored yet")
    if tau == 0:
        tensor[encode_move(*max_index)] = 1
        return tensor
    for move, edge in root.children.items():
        denominator += (edge.n / max_n) ** (1 / tau)
    for move, edge in root.children.items():
        tensor[encode_move(*move)] = (edge.n / max_n) ** (1 / tau) / denominator
    return tensor

def sample_move (pi) :
    action = torch.multinomial(pi, num_samples = 1).item()
    return decode_move(action)

def self_play (model, num_simulations, tau = 1.0, c_puct = 1.0) :
    model.eval()
    state = GameState()
    history = []
    while not state.game_over:
        if not has_move(state.board, state.cur_player):
            pass_turn(state)
            continue
        root = search(state, model, num_simulations, c_puct, True)
        pi = root_to_pi(root, 1.0)
        if len(history) <= 15:
            move_pi = root_to_pi(root, tau)
        else:
            move_pi = root_to_pi(root, 0)
        r, c = sample_move(move_pi)
        tensor = encode(state)
        history.append((tensor, pi, state.cur_player))
        if not apply_move(state, r, c):
            raise ValueError("Invalid move")
    black, white = get_score(state.board)
    winner = 1 if black > white else (0 if black == white else -1)
    samples = []
    for tensor, pi, player in history:
        samples.append((tensor, pi, player * winner))
    return state, samples