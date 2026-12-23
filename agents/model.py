import torch
import torch.nn as nn

class PolicyValueNet (nn.Module) :
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 32, kernel_size = 3, padding = 1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size = 3, padding = 1)
        self.policy = nn.Linear(4096, 64)
        self.value = nn.Linear(4096, 1)
    def forward(self, x):
        x = self.conv1 (x)
        x = torch.relu(x)
        x = self.conv2 (x)
        x = torch.relu(x)
        x = torch.flatten(x, start_dim = 1)
        p = self.policy(x)
        v = self.value(x)
        v = torch.tanh(v)
        return p, v