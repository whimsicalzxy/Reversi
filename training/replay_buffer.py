from collections import deque
import random
import torch

class ReplayBuffer () :
    def __init__(self, capacity):
        self.buffer = deque(maxlen = capacity)
    def add_game(self, samples):
        self.buffer.extend(samples)
    def __len__(self):
        return len(self.buffer)
    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        states, pis, zs = zip(*batch)
        tensor_state = torch.stack(states)
        tensor_pi = torch.stack(pis)
        z = torch.tensor(zs, dtype = torch.float32).unsqueeze(1)
        return tensor_state, tensor_pi, z
    def save(self, path):
        data = {"capacity": self.buffer.maxlen, "samples": list(self.buffer)}
        torch.save(data, path)
    def load(self, path):
        data = torch.load(path, map_location = "cpu", weights_only = True)
        self.buffer = deque(data["samples"], maxlen = self.buffer.maxlen)