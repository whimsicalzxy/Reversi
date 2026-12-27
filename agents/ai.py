from agents.minimax import best_move
from functools import lru_cache
from checkpoint_paths import model_path

depths = {"easy": 3, "normal": 5, "hard": 6}
neural_levels = {"easy": (20, 50), "normal": (80, 100), "hard": (200, 150)}
ai_types = ("traditional", "neural")

def traditional_ai_choose_move(state, level):
    return best_move(state, depths[level])

@lru_cache(maxsize=3)
def _web_model(round_id):
    # Load PyTorch only when neural AI is selected.
    import torch
    from agents.neural_ai import load_model
    torch.set_num_threads(1)
    return load_model(model_path(round_id))

def choose_move(state, level, ai_type="traditional"):
    if ai_type == "traditional":
        return traditional_ai_choose_move(state, level)
    if ai_type == "neural":
        from agents.neural_ai import neural_ai_choose_move
        round_id, simulations = neural_levels[level]
        return neural_ai_choose_move(state, _web_model(round_id), simulations)
    raise ValueError("Unknown AI type")
