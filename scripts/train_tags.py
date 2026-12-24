"""The part that marks names and places: a small network of three layers that looks at the whole message, not only at the next word.

It has to tell "we are at the bridge" from "the bridge is gone". Input: one vector per word from the untouched language model. It runs with numpy.
"""
import random

import numpy as np

SIZE, STEPS = 112, (1, 2, 4)  # each layer looks further away: 1, 2 and 4 words to each side


def train(data, seed: int = 0, epochs: int = 8, log=print) -> dict:
    """data: (vectors, shapes, tags, weight) of each message. Returns the arrays for heads.npz."""
    import torch
    F = torch.nn.functional
    torch.manual_seed(seed)
    random.seed(seed)

    class Net(torch.nn.Module):
        def __init__(self, width, extra):
            super().__init__()
            self.first = torch.nn.Linear(width + extra, SIZE)
            self.look = torch.nn.ModuleList(torch.nn.Linear(3 * SIZE, SIZE) for _ in STEPS)
            self.last = torch.nn.Linear(2 * SIZE, 7)
            self.drop = torch.nn.Dropout(0.3)

        def forward(self, x, mask):
            h = torch.relu(self.first(self.drop(x))) * mask
            for layer, d in zip(self.look, STEPS):
                left, right = F.pad(h, (0, 0, d, 0))[:, :-d], F.pad(h, (0, 0, 0, d))[:, d:]
                h = (h + torch.relu(layer(self.drop(torch.cat([h, left, right], -1))))) * mask
            mean = (h.sum(1, keepdim=True) / mask.sum(1, keepdim=True)).expand_as(h)
            return self.last(self.drop(torch.cat([h, mean], -1)))
    net = Net(data[0][0].shape[1], data[0][1].shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.02)
    total = epochs * (len(data) // 32)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=total + epochs + 1)
    for ep in range(epochs):
        order = sorted(range(len(data)), key=lambda i: len(data[i][2]) + random.random() * 6)
        parts = [order[i:i + 32] for i in range(0, len(order), 32)]
        random.shuffle(parts)
        loss_sum = 0
        for p in parts:
            n = max(len(data[i][2]) for i in p)
            x, y, m, w = torch.zeros(len(p), n, data[0][0].shape[1] + data[0][1].shape[1]), torch.full((len(p), n), -100), torch.zeros(len(p), n, 1), torch.zeros(len(p), n)
            for k, i in enumerate(p):
                v, s, t, weight = data[i]
                x[k, :len(t)] = torch.from_numpy(np.concatenate([v * 10, s * 0.5], 1).astype(np.float32))
                y[k, :len(t)], m[k, :len(t)], w[k, :len(t)] = torch.tensor(t), 1, weight
            out = net(x, m)
            loss = (F.cross_entropy(out.reshape(-1, 7), y.reshape(-1), reduction="none", ignore_index=-100) * w.reshape(-1)).sum() / w.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
            plan.step()
            loss_sum += float(loss.detach())
        log(f"round {ep + 1}: loss {loss_sum / len(parts):.4f}", flush=True)
    out = {"first_w": net.first.weight.T, "first_b": net.first.bias, "last_w": net.last.weight.T, "last_b": net.last.bias}
    for i, layer in enumerate(net.look):
        out |= {f"look{i}_w": layer.weight.T, f"look{i}_b": layer.bias}
    return {"tags_" + k: v.detach().numpy() for k, v in out.items()}

