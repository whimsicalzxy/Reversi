import torch

w = torch.tensor(2.0, requires_grad = True)
u = 2 * w
v = w + 1
L_1 = (u - 1) ** 2
L_2 = (v - 5) ** 2
L = L_1 + L_2

L.backward()

print(w.grad)

import torch.nn.functional as F
import math
l = torch.tensor([0.0, math.log(3)], requires_grad = True)
log_p = F.log_softmax(l, dim = 0)
pis = torch.tensor([0.75, 0.25])
H = -(pis * log_p).sum()
H.backward()
print(l.grad)