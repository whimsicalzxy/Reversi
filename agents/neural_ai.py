import torch
from agents.model import PolicyValueNet
from agents.mcts import search
from checkpoint_paths import model_path

def load_model(path):
    model = PolicyValueNet()
    data = torch.load(path, map_location="cpu", weights_only=True)
    model.load_state_dict(data["model_state_dict"])
    model.eval()
    return model

def neural_ai_choose_move(state, model, num_simulations, c_puct=1.0):
    node = search(state, model, num_simulations, c_puct)
    if not node.children:
        return None
    move, edge = max(node.children.items(), key=lambda item: item[1].n)
    return move if edge.n > 0 else None

def make_neural_player(round_id, num_simulations):
    model = load_model(model_path(round_id))
    return lambda state: neural_ai_choose_move(state, model, num_simulations)
