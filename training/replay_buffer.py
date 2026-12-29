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
        new_batch = []
        for state, pi, z in batch:
            op = random.randrange(8)
            state = torch.rot90(state, op % 4, dims = (-2, -1))
            pi = pi.reshape((8, 8))
            pi = torch.rot90(pi, op % 4, dims = (-2, -1))
            if op >= 4:
                state = torch.flip(state, dims = (-1, ))
                pi = torch.flip(pi, dims = (-1, ))
            pi = pi.reshape(64)
            new_batch.append((state, pi, z))
        states, pis, zs = zip(*new_batch)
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