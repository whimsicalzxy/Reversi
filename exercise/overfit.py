from agents.model import PolicyValueNet
from training.self_play import self_play
from training.replay_buffer import ReplayBuffer
from training.train import train_step
import torch

model = PolicyValueNet()
state, samples = self_play(model, 21)
buffer = ReplayBuffer(100)
buffer.add_game(samples)
s, pi, z = buffer.sample(8)
optimizer = torch.optim.Adam(model.parameters(), lr = 0.001)
for i in range(100):
    L_1, L_2, L_3 = train_step(model, optimizer, s, pi, z)
    if i == 0 or (i + 1) % 10 == 0:
        print(L_1, L_2, L_3)