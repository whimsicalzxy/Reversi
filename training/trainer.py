from agents.model import PolicyValueNet
import torch
from training.replay_buffer import ReplayBuffer
from training.self_play import self_play
from training.train import train_batches
from pathlib import Path
import time
import subprocess

def save_checkpoint (model, optimizer, round_id, path) :
    data = {
        "round" : round_id,
        "model_state_dict" : model.state_dict(),
        "optimizer_state_dict" : optimizer.state_dict()
    }
    torch.save(data, path)

def load_checkpoint (model, optimizer, path):
    data = torch.load(path, map_location = "cpu", weights_only = True)
    model.load_state_dict(data["model_state_dict"])
    optimizer.load_state_dict(data["optimizer_state_dict"])
    return data["round"]

def main () :
    torch.set_num_threads(1)
    Path("checkpoints").mkdir(exist_ok = True)
    rounds = 100
    resume_round = 50
    games_per_round = 20
    num_simulations = 120
    tau = 1.0
    c_puct = 1.0

    capacity = 30000
    batch_size = 64
    num_batches = 100
    lr = 0.001
    model = PolicyValueNet()
    optimizer = torch.optim.Adam(model.parameters(), lr)
    buffer = ReplayBuffer(capacity)
    if resume_round == 0:
        save_checkpoint(model, optimizer, 0, "checkpoints/model_0000.pt")
    else:
        load_checkpoint(model, optimizer, f"checkpoints/model_{resume_round:04d}.pt")
        buffer.load(f"checkpoints/buffer_{resume_round:04d}.pt")
    
    for round in range(resume_round, rounds):
        start = time.perf_counter()
        for j in range(games_per_round):
            state, samples = self_play(model, num_simulations, tau, c_puct)
            buffer.add_game(samples)
        if len(buffer) >= batch_size:
            L, L_policy, L_value = train_batches(model, optimizer, buffer, batch_size, num_batches)
            with open("checkpoints/training_log.csv", "a", encoding = "utf-8") as f:
                if f.tell() == 0:
                    f.write("round,buffer_size,loss,policy_loss,value_loss\n")
                f.write(f"{round + 1},{len(buffer)},{L},{L_policy},{L_value}\n")   
            print(f"Loss: {L:.4f} | Policy: {L_policy:.4f} | Value: {L_value:.4f}")
        save_checkpoint(model, optimizer, round + 1, f"checkpoints/model_{round + 1:04d}.pt")
        buffer.save(f"checkpoints/buffer_{round + 1:04d}.pt")
        elapsed = time.perf_counter() - start
        print(f"Round {round + 1} / {rounds}: {elapsed:.2f} s")

if __name__ == "__main__" :
    main()
    # time.sleep(60)
    # subprocess.run(["shutdown", "/s", "/t", "0"])