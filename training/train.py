import torch.nn.functional as F

def compute_loss (p, v, pi, z) :
    log_p = F.log_softmax(p, dim = 1)
    L_policy = - (pi * log_p).sum(dim = 1).mean()
    L_value = F.mse_loss(v, z)
    L = L_policy + L_value
    return L, L_policy, L_value

def train_step (model, optimizer, s, pi, z) :
    model.train()
    device = next(model.parameters()).device
    s = s.to(device)
    pi = pi.to(device)
    z = z.to(device)
    optimizer.zero_grad()
    p, v = model(s)
    L, L_policy, L_value = compute_loss(p, v, pi, z)
    L.backward()
    optimizer.step()
    return L.item(), L_policy.item(), L_value.item()

def train_batches (model, optimizer, buffer, batch_size, num_batches) :
    L_average = L_policy_average = L_value_average = 0
    for i in range(num_batches):
        s, pi, z = buffer.sample(batch_size)
        L, L_policy, L_value = train_step(model, optimizer, s, pi, z)
        L_average += L
        L_policy_average += L_policy
        L_value_average += L_value
    L_average /= num_batches
    L_policy_average /= num_batches
    L_value_average /= num_batches
    return L_average, L_policy_average, L_value_average