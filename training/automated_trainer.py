from concurrent.futures import ProcessPoolExecutor
from training.trainer import main as train
from training.evaluate import benchmark_model, show_result, log_evaluation
import torch
from contextlib import redirect_stdout, redirect_stderr
from checkpoint_paths import CHECKPOINTS
LOG_DIR = CHECKPOINTS / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

def evaluate_round (round_id) :
    path = LOG_DIR / f"evaluation_{round_id:04d}.log"
    with open(path, "a", encoding = "utf-8", buffering = 1) as f:
        with redirect_stdout(f), redirect_stderr(f):
            torch.set_num_threads(1)
            results = benchmark_model(round_id, num_simulations = 100, num_game = 100, depths = (3, ))
            info1 = {
                "type": 1,
                "round": round_id,
                "simulations": 100,
                "depth": None
            }
            info2 = {
                "type": 2,
                "round": None,
                "simulations": None,
                "depth": None
            }
            for depth, result in results.items():
                info2["depth"] = depth
                show_result(result)
                log_evaluation(result, info1, info2)
            return results

def main () :
    stages = {300, 350, 400, 450, 500}
    tasks = []
    with open(LOG_DIR / "training_output.log", "a", encoding = "utf-8", buffering = 1) as f:
        with redirect_stdout(f), redirect_stderr(f):
            with ProcessPoolExecutor(max_workers = 1) as pool:
                def on_checkpoint (round_id) :
                    if round_id in stages:
                        task = pool.submit(evaluate_round, round_id)
                        tasks.append(task)
                train(resume_round = 264, rounds = 500, on_checkpoint = on_checkpoint)
                for task in tasks:
                    task.result()

if __name__ == "__main__" :
    main()