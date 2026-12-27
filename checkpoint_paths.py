from pathlib import Path

CHECKPOINTS = Path(__file__).resolve().parent / "checkpoints"
MODEL_DIR = CHECKPOINTS / "model"
BUFFER_DIR = CHECKPOINTS / "buffer"

def model_path(round_id):
    return MODEL_DIR / f"model_{round_id:04d}.pt"

def buffer_path(round_id):
    return BUFFER_DIR / f"buffer_{round_id:04d}.pt"

def ensure_checkpoint_dirs():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    BUFFER_DIR.mkdir(parents=True, exist_ok=True)
