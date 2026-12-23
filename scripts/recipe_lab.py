"""Which training recipe teaches the most? Tried for free on a small model of the same family before spending credits on a big one.

  python scripts/recipe_lab.py REAL_FOLDER MODEL LEARNING_RATE EPOCHS

Same question, same lessons and same LoRA shape as the run in Adaption. One in five of our labels of real messages, and one in four of the opened
double meanings, are taken out of the lessons and kept to judge. Part D and data/real_test_labels.txt are never read.
"""
import json
import random
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from adaption_data import prompt, rows  # noqa: E402
from adaption_exam import read  # noqa: E402
from faro.understand import fold  # noqa: E402

folder, name, lr, epochs = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
random.seed(12), torch.manual_seed(12)
every = [(t, i, bool(h), bool(d), n) for t, i, h, d, n in rows(folder) if i]
tricky = {fold(x.split("|", 4)[4]) for x in (ROOT / "data/tricky.txt").read_text().splitlines() if x[:2] in ("A|", "B|", "C|")}
bucket = lambda t: zlib.crc32(fold(t).encode())  # noqa: E731
part = {t: "tricky" if fold(t) in tricky and bucket(t) % 4 == 0 else "real" if n == 2 and bucket(t) % 5 == 0 else "" for t, _, _, _, n in every}
judge = list({t: (t, i, h, d, part[t]) for t, i, h, d, n in every if part[t]}.values())
random.shuffle(judge)
judge = [r for r in judge if r[4] == "tricky"] + [r for r in judge if r[4] == "real"][:200]
hidden = {fold(r[0]) for r in judge}
lessons = [(t, json.dumps({"intent": i, "hurt": h, "death": d})) for t, i, h, d, n in every for _ in range(n) if not part[t] and fold(t) not in hidden]

tok = AutoTokenizer.from_pretrained(name)
net = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32)


def ask(text):
    m = [{"role": "user", "content": prompt(text)}]
    try:
        return tok.apply_chat_template(m, add_generation_prompt=True, enable_thinking=False, tokenize=False)
    except TypeError:
        return tok.apply_chat_template(m, add_generation_prompt=True, tokenize=False)


if epochs:
    net = get_peft_model(net, LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM"))
    data = [(tok(ask(t), add_special_tokens=False).input_ids, tok(a + tok.eos_token, add_special_tokens=False).input_ids) for t, a in lessons]
    size, total = 8, epochs * (len(data) // 8)
    opt = torch.optim.AdamW([p for p in net.parameters() if p.requires_grad], lr=lr, weight_decay=0.0)
    warm = max(1, total // 10)
    plan = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / warm if s < warm else 0.1 + 0.45 * (1 + __import__("math").cos(3.14159 * (s - warm) / max(1, total - warm))))
    t0, step, seen = time.time(), 0, 0.0
    net.train()
    for _ in range(epochs):
        random.shuffle(data)
        groups = [sorted(data[k:k + 400], key=lambda d: len(d[0])) for k in range(0, len(data), 400)]
        batches = [g[k:k + size] for g in groups for k in range(0, len(g) - size + 1, size)]
        random.shuffle(batches)
        for b in batches:
            long = max(len(p) + len(a) for p, a in b)
            ids = torch.tensor([p + a + [tok.pad_token_id or 0] * (long - len(p) - len(a)) for p, a in b])
            mask = torch.tensor([[1] * (len(p) + len(a)) + [0] * (long - len(p) - len(a)) for p, a in b])
            want = torch.tensor([[-100] * len(p) + a + [-100] * (long - len(p) - len(a)) for p, a in b])
            loss = net(input_ids=ids, attention_mask=mask, labels=want).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step(), plan.step(), opt.zero_grad()
            step, seen = step + 1, seen * 0.95 + loss.item() * 0.05
            if step in (5, 25) or step % 100 == 0:
                print(step, "of", total, f"loss {seen / (1 - 0.95 ** step):.4f} {time.time() - t0:.0f} s", flush=True)
net.eval()
n = {"tricky": Counter(), "real": Counter()}
for text, intent, hurt, death, where in judge:
    e = tok(ask(text), add_special_tokens=False, return_tensors="pt")
    with torch.inference_mode():
        y = net.generate(**e, max_new_tokens=40, do_sample=False)
    g = read(tok.decode(y[0][e["input_ids"].shape[1]:], skip_special_tokens=True))
    c = n[where]
    c["messages"] += 1
    c["invalid"] += g is None
    g = g or {"intent": "", "hurt": False, "death": False}
    team = ("help", "medical")
    c["understood"] += g["intent"] == intent or (g["intent"] in team and intent in team)
    c["hurt"] += hurt
    c["hurt marked"] += hurt and g["hurt"]
    c["fine marked as hurt"] += g["hurt"] and not hurt
    c["deaths"] += death
    c["deaths seen"] += death and g["death"]
    c["death by mistake"] += g["death"] and not death
print(json.dumps({"model": name, "learning rate": lr, "epochs": epochs, "lessons": len(lessons), **n}))
