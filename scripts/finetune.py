"""Teach the whole reader, not only its last layer. Free: it runs on GitHub's machines (.github/workflows/finetune.yml).

  python scripts/finetune.py REAL_FOLDER fold --k 0 --base small --lr 3e-5 --epochs 4 --out p.json    learn on 4 parts of 5, answer the fifth
  python scripts/finetune.py REAL_FOLDER compare p*.json                                             totals only, next to the frozen reader
  python scripts/finetune.py REAL_FOLDER member --lr 3e-5 --epochs 4 --seed 1 --out m1.pt             one voter, taught with everything
  python scripts/finetune.py REAL_FOLDER merge m1.pt m2.pt m3.pt --out model/tuned                   all voters in one ONNX file

Lessons: our invented emails, sayings, deaths and pairs, the opened parts of data/tricky.txt, and real disaster messages (Robert Munro, CC BY 4.0)
in English and in the writer's own words, mostly Haitian Creole and French. The messages stay out of this repository.
Never a lesson: part D of data/tricky.txt, data/benchmark.txt, data/blind.txt and the whole test split. The script stops if one gets in.
"""
import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from faro.semantic import TAGS, WORD  # noqa: E402
from faro.understand import DEATH, INTENTS, MEDICAL, OFFER, SEARCH, fold  # noqa: E402

BASES = {"small": "intfloat/multilingual-e5-small", "base": "intfloat/multilingual-e5-base"}
HURT = re.compile(MEDICAL.pattern + r"|\bsick|\bill\b|medic|medec|disease|hospital|infect|pneumon|diarr|first aid|health|clinic|rub+l|debris|rescue|buried|trapped|hurt|pain")
KIND = {"H": "help", "M": "medical", "S": "search", "O": "offer", "X": "other", "A": "safe"}
SCALE = 10


def lines(name):
    return [x for x in (ROOT / "data" / name).read_text().splitlines() if x and x[0] != "#"]


def one(text, intent, hurt, death, weight, source, group, tags=None):
    return {"text": " ".join(text.split()) if tags is None else text, "intent": INTENTS.index(intent) if intent else -1, "hurt": -1 if hurt is None else int(hurt),
            "death": -1 if death is None else int(death), "w": weight, "source": source, "fold": zlib.crc32(str(group).encode()) % 5, "tags": tags}


def spans(text, g):
    out = []
    for kind, v in [("R", g["reporter"])] + [("P", p["name"]) for p in g["people"] if p["name"] != g["reporter"]] + [("L", g["location"])]:
        i = text.find(v) if v else -1
        if i >= 0:
            out.append((i, i + len(v), kind))
    return out


a_posts = None  # the CrisisLex folder


def posts(folder: Path) -> list[dict]:
    """What people posted during disasters, in Spanish, Portuguese and French (CrisisLexT26, MIT). Half of our labels teach. The crowd's own labels
    count little and say only one thing: sympathy, news and advice are not a call for help. Nothing that repeats an exam post gets in."""
    from tweets_test import clean
    key = lambda t: re.sub(r"\W|@\w+", "", fold(t))[:60]  # noqa: E731
    own, exam = (dict(x.split() for x in lines(n)) for n in ("tweets_labels.txt", "tweets_test_labels.txt"))
    rows = []
    for f in sorted((folder / "data/CrisisLexT26").glob("*/*labeled.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8", errors="replace"), skipinitialspace=True):
            r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
            rows.append((r["Tweet ID"], clean(r["Tweet Text"]), r["Information Type"], any(e in f.name for e in ("Costa_Rica", "Guatemala", "Venezuela", "Spain_train", "Brazil", "Megantic"))))
    seen, out = {key(t) for i, t, _, _ in rows if i in exam}, []
    for i, t, kind, ours in sorted(rows, key=lambda r: r[0] not in own):
        if i in exam or key(t) in seen or len(t.split()) < 3:
            continue
        seen.add(key(t))
        code = own.get(i)
        if code:
            sure = "~" not in code
            out.append(one(t, KIND.get(code[0]), "+" in code if sure or "+" in code else None, "D" in code if sure or "D" in code else None, 2, "posts", "post" + i))
        elif ours and kind in ("Sympathy and support", "Caution and advice", "Other Useful Information"):
            out.append(one(t, "other", None, True if DEATH.search(fold(t)) else None, 0.3, "volunteers", "post" + i))
    return out


def lessons(folder: Path) -> list[dict]:
    out = []
    for r in map(json.loads, lines("train.jsonl")):
        text, g = r["prompt"].split("Email:\n", 1)[1], json.loads(r["completion"])
        out.append(one(text, g["intent"], g["medical"], None if DEATH.search(fold(text)) else False, 0.5, "invented", "never", spans(text, g)))
    for n, x in enumerate(lines("figurative.txt")):
        i, h, t = x.split("|", 2)
        out.append(one(t, None if i == "-" else i, h == "+", False, 3, "hard", f"f{n // 4}"))
    for n, x in enumerate(lines("pairs.txt")):  # a pair stays together: the answer to one must not teach the other
        i, h, d, t = x.split("|", 3)
        out.append(one(t, None if i == "-" else i, None if d == "1" else h == "+", d == "1", 3, "hard", f"p{n // 6}"))
    for n, x in enumerate(lines("deaths.txt")):
        out.append(one(x[2:], None, None, x[0] == "1", 3, "hard", f"d{n // 4}"))
    for n, x in enumerate(y for y in lines("tricky.txt") if y[0] in "ABC"):
        _, danger, death, right, t = x.split("|", 4)
        out.append(one(t, right if "," not in right and death != "yes" else None, None if death == "yes" else danger == "up", None if death == "any" else death == "yes", 3, "hard", f"t{n // 4}"))
    own = dict(x.split() for x in lines("real_labels.txt"))
    for part in ("training", "validation"):
        for r in csv.DictReader(open(folder / f"disaster_response_{part}.csv", encoding="utf-8-sig")):
            text, t, mine = r["message"], fold(r["message"]), own.pop(r["id"], None)
            if r["genre"] != "direct" or not text.strip():
                continue
            if mine:
                intent, hurt, death, w = KIND.get(mine[0]), "+" in mine, "D" in mine, 3
            else:
                crowd = "1" in (r["medical_help"], r["medical_products"], r["search_and_rescue"])
                intent = None if SEARCH.search(t) else "help" if r["request"] == "1" else "other" if r["related"] == "0" and not OFFER.search(t) else None
                hurt = crowd if crowd == bool(HURT.search(t)) else None  # volunteers and words must agree
                death, w = (False if r["death"] == "0" and not DEATH.search(t) else True if r["death"] == "1" and DEATH.search(t) else None), 0.3
            for body, kind in ((text, "real"), (r["original"], "own words")):
                if len(body.split()) > 2 and (kind == "real" or fold(body) != t):
                    out.append(one(body, intent, hurt, death, w, kind if mine else "volunteers", t))
    if a_posts:
        out += posts(a_posts)
    exams = {fold(x.split("|", 4)[4]) for x in lines("tricky.txt") if x[0] == "D"} | {fold(x.split("|", 1)[1]) for x in lines("benchmark.txt") + lines("blind.txt") if "|" in x}
    for r in csv.DictReader(open(folder / "disaster_response_test.csv", encoding="utf-8-sig")):
        exams |= {fold(" ".join(r[k].split())) for k in ("message", "original") if len(r[k].split()) > 5}
    kept = [r for r in out if fold(" ".join(r["text"].split())) not in exams]
    print(f"{len(kept)} lessons, {len(out) - len(kept)} left out because they are in an exam", flush=True)
    assert len(out) - len(kept) < 250
    return kept


def net(base):
    import torch
    from transformers import AutoModel, AutoTokenizer
    tok, enc = AutoTokenizer.from_pretrained(BASES[base]), AutoModel.from_pretrained(BASES[base])
    d = enc.config.hidden_size
    with torch.no_grad():  # the server keeps the word table in 4 bits (scripts/shrink.py): learn over that same table, not over a better one
        w = enc.get_input_embeddings().weight
        b = w.reshape(w.shape[0], -1, 32)
        low, high = b.amin(-1, keepdim=True).clamp(max=0), b.amax(-1, keepdim=True).clamp(min=0)
        step = ((high - low) / 15).clamp(min=1e-9)
        zero = (-low / step).round().clamp(0, 15)
        w.copy_((((b / step).round() + zero).clamp(0, 15) - zero).mul(step).reshape(w.shape))

    class Reader(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.enc, self.intent, self.risk, self.death, self.tag = enc, torch.nn.Linear(d, 6), torch.nn.Linear(d, 1), torch.nn.Linear(d, 1), torch.nn.Linear(d, 7)

        def forward(self, ids, mask):
            h = self.enc(input_ids=ids, attention_mask=mask).last_hidden_state
            v = torch.nn.functional.normalize((h * mask[..., None]).sum(1) / mask.sum(1, keepdim=True), dim=-1)
            return v, self.intent(v * SCALE), self.risk(v * SCALE)[:, 0], self.death(v * SCALE)[:, 0], self.tag(h)
    return tok, Reader()


def batch(tok, rows):
    import torch
    e = tok(["query: " + r["text"] for r in rows], padding=True, truncation=True, max_length=128, return_offsets_mapping=True, return_tensors="pt")
    tags = torch.full(e["input_ids"].shape, -100)
    for n, r in enumerate(rows):
        if r["tags"] is None:
            continue
        words = [(m.start() + 7, m.end() + 7) for m in WORD.finditer(r["text"])]
        for j, (a, b) in enumerate(e["offset_mapping"][n].tolist()):
            if b > 7 and any(a < y and b > x for x, y in words):
                hit = next(((x + 7, k) for x, y, k in r["tags"] if a < y + 7 and b > x + 7), None)
                tags[n, j] = TAGS.index("O" if hit is None else ("B-" if a <= hit[0] else "I-") + hit[1])
    return e["input_ids"], e["attention_mask"], tags


def learn(tok, model, data, a):
    import torch
    F = torch.nn.functional
    for p in model.enc.embeddings.parameters():  # the words stay as they are: languages without lessons keep what they knew
        p.requires_grad = False
    pools = {k: [r for r in data if r["source"] == k] for k in ("invented", "volunteers")}
    core = [r for r in data if r["source"] not in pools]
    head = [p for n, p in model.named_parameters() if not n.startswith("enc.")]
    opt = torch.optim.AdamW([{"params": [p for p in model.enc.parameters() if p.requires_grad], "lr": a.lr}, {"params": head, "lr": 1e-3}], weight_decay=0.01)
    size = len(core) + 3000 + 3000
    steps, n, t0 = a.epochs * (size // 32), 0, time.time()
    plan = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / (0.1 * steps), max(0.02, (steps - s) / (0.9 * steps))))
    up = {k: min(8, (sum(r["w"] for r in core if r[k] == 0) / max(1, sum(r["w"] for r in core if r[k] == 1))) ** 0.7) for k in ("hurt", "death")}
    model.train()
    for ep in range(a.epochs):
        rows = core + random.sample(pools["invented"], 3000) + random.sample(pools["volunteers"], min(3000, len(pools["volunteers"])))
        random.shuffle(rows)
        rows = [r for i in range(0, len(rows), 640) for r in sorted(rows[i:i + 640], key=lambda r: len(r["text"]))]
        parts = [rows[i:i + 32] for i in range(0, len(rows), 32)]
        random.shuffle(parts)
        for b in parts:
            ids, mask, tags = batch(tok, b)
            _, yi, yh, yd, yt = model(ids, mask)
            w = torch.tensor([r["w"] for r in b])
            loss = 0.3 * F.cross_entropy(yt.reshape(-1, 7), tags.reshape(-1)) if (tags >= 0).any() else 0
            gi, gh, gd = (torch.tensor([r[k] for r in b]) for k in ("intent", "hurt", "death"))
            loss = loss + (F.cross_entropy(yi, gi.clamp(min=0), reduction="none") * w * (gi >= 0)).sum() / w.sum()
            for y, g, k in ((yh, gh, "hurt"), (yd, gd, "death")):
                loss = loss + (F.binary_cross_entropy_with_logits(y, g.clamp(min=0).float(), reduction="none", pos_weight=torch.tensor(up[k])) * w * (g >= 0)).sum() / w.sum()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            plan.step()
            n += 1
            if n % 100 == 0:
                print(f"step {n} of {a.epochs * len(parts)}, loss {float(loss):.3f}, {time.time() - t0:.0f} s", flush=True)
    model.eval()


def answers(tok, model, rows):
    import torch
    v, p = [], []
    with torch.inference_mode():
        for i in range(0, len(rows), 64):
            ids, mask, _ = batch(tok, [dict(r, tags=None) for r in rows[i:i + 64]])
            x, yi, yh, yd, _ = model(ids, mask)
            v.append(x.numpy())
            p.append(torch.cat([yi.softmax(-1), yh.sigmoid()[:, None], yd.sigmoid()[:, None]], 1).numpy())
    return np.concatenate(v), np.concatenate(p)


def frozen(X, data, Z):
    """What we do today: the same lessons, but only a last layer learns."""
    from sklearn.linear_model import LogisticRegression
    out = []
    for k, C in (("intent", 3), ("hurt", 1), ("death", 3)):
        y = np.array([r[k] for r in data])
        w = np.array([r["w"] for r in data])[y >= 0]
        x, y = X[y >= 0], y[y >= 0]
        m = LogisticRegression(C=C, max_iter=3000).fit(x, y, sample_weight=w * (len(y) / (len(set(y.tolist())) * np.bincount(y)))[y])
        p = m.predict_proba(Z)
        out.append(p if k == "intent" else p[:, 1:])
    return np.concatenate(out, 1)


def do_fold(a):
    data = lessons(a.folder)
    test = [r for r in data if r["fold"] == a.k and r["source"] in ("hard", "real", "own words", "posts")]
    data = [r for r in data if r["fold"] != a.k or r["source"] == "invented"]
    tok, model = net(a.base)
    model.eval()
    some = [r for r in data if r["source"] != "invented" or random.random() < 0.3]
    X, _ = answers(tok, model, some)
    Z, _ = answers(tok, model, test)
    old = frozen(X, some, Z)
    learn(tok, model, data, a)
    _, new = answers(tok, model, test)
    Path(a.out).write_text(json.dumps({"name": f"{a.base} lr {a.lr} epochs {a.epochs}", "base": a.base, "k": a.k, "rows": [{k: r[k] for k in ("source", "intent", "hurt", "death")} for r in test],
                                       "old": np.round(old, 4).tolist(), "new": np.round(new, 4).tolist()}))


def compare(a):
    from sklearn.metrics import average_precision_score, roc_auc_score
    runs, seen = {}, set()
    for f in a.files:
        x = json.loads(Path(f).read_text())
        for who, name in (("old", f"{x['base']}, only the last layer"), ("new", x["name"])):
            if (name, x["k"]) not in seen:  # the frozen reader is in every file; count it once
                seen.add((name, x["k"]))
                rows, p = runs.setdefault(name, ([], []))
                rows.extend(x["rows"]), p.extend(x[who])
    for source in ("hard", "real", "own words", "posts"):
        print(f"\n{source}")
        for name, (rows, p) in sorted(runs.items()):
            use = [i for i, r in enumerate(rows) if r["source"] == source]
            P = np.array([p[i] for i in use])
            out = [f"{name:34}"]
            y = np.array([rows[i]["intent"] for i in use])
            care = {INTENTS.index("medical"): INTENTS.index("help")}
            same = np.array([care.get(q, q) for q in P[:, :6].argmax(1)]) == np.array([care.get(q, q) for q in y])
            out.append(f"intent {same[y >= 0].mean():.3f} of {(y >= 0).sum()}")
            for col, k in ((6, "hurt"), (7, "death")):
                y = np.array([rows[i][k] for i in use])
                q, y = P[y >= 0, col], y[y >= 0]
                if y.sum() < 5:
                    continue
                order = np.sort(q[y == 0])[::-1]
                at = [float((q[y == 1] > order[int(s * len(order))]).mean()) for s in (0.02, 0.05, 0.1)]
                out.append(f"{k} {y.sum()}: AUC {roc_auc_score(y, q):.3f} AP {average_precision_score(y, q):.3f} caught with 2/5/10% false {at[0]:.2f} {at[1]:.2f} {at[2]:.2f}")
            print("  " + " | ".join(out))


def member(a):
    """One voter: learn on everything and keep what changed. The word table never changes, so it is not saved."""
    import torch
    tok, model = net(a.base)
    learn(tok, model, lessons(a.folder), a)
    hard = [r["text"] for r in lessons(a.folder) if r["source"] == "hard"][::4]
    _, p = answers(tok, model, [{"text": t, "tags": None} for t in hard])
    torch.save({"state": {k: v.half() if v.is_floating_point() else v for k, v in model.state_dict().items() if "enc.embeddings" not in k}, "check": p}, a.out)


def merge(a):
    """All the voters and the untouched reader (it marks names and places) in one file. They share the word table, so each voter adds only 21 MB."""
    import copy

    import onnxruntime as ort
    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic
    tok, first = net(a.base)
    first.eval()
    voters, checks = [], []
    for f in sorted(a.files):
        x, m = torch.load(f, weights_only=False), copy.deepcopy(first)
        lost = m.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in x["state"].items()}, strict=False)
        assert all("enc.embeddings" in k for k in lost.missing_keys) and not lost.unexpected_keys
        m.enc.embeddings = first.enc.embeddings
        voters.append(m.eval()), checks.append(x["check"])

    class All(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.first, self.voters = first.enc, torch.nn.ModuleList(m.enc for m in voters)

        def forward(self, input_ids, attention_mask):
            seen = [m(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state for m in self.voters]
            mask = attention_mask[..., None].float()
            v = torch.stack([(h * mask).sum(1) / mask.sum(1) for h in seen], 1)
            return self.first(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state, v / v.norm(dim=-1, keepdim=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    e = tok(["query: hola", "query: the water is rising"], padding=True, return_tensors="pt")
    ax = {0: "batch", 1: "words"}
    torch.onnx.export(All().eval(), (e["input_ids"], e["attention_mask"]), str(out / "full.onnx"), input_names=["input_ids", "attention_mask"], output_names=["last_hidden_state", "votes"],
                      dynamic_axes={"input_ids": ax, "attention_mask": ax, "last_hidden_state": ax, "votes": {0: "batch"}}, opset_version=17, dynamo=False)
    quantize_dynamic(str(out / "full.onnx"), str(out / "model_quantized.onnx"), weight_type=QuantType.QInt8, per_channel=True, reduce_range=True)
    (out / "full.onnx").unlink()
    tok.backend_tokenizer.save(str(out / "tokenizer.json"))
    h = {f"{n}_{k}": np.stack([getattr(getattr(m, n), "weight" if k == "w" else "bias").detach().numpy().T * (SCALE if k == "w" else 1) for m in voters]) for n in ("intent", "risk", "death") for k in "wb"}
    np.savez_compressed(out / "sentence_heads.npz", **{k: v.astype(np.float32) for k, v in h.items()})
    run, gap = ort.InferenceSession(str(out / "model_quantized.onnx")), []
    for i, t in enumerate(r["text"] for r in [r for r in lessons(a.folder) if r["source"] == "hard"][::4]):  # small file against full model
        e = tok(["query: " + t], truncation=True, max_length=128, return_tensors="np")
        v = run.run(["votes"], {k: e[k].astype(np.int64) for k in ("input_ids", "attention_mask")})[0][0]
        gap += [abs(1 / (1 + np.exp(-float((v[k] @ h["risk_w"][k] + h["risk_b"][k]).item()))) - checks[k][i, 6]) for k in range(len(voters))]
    print(f"danger, small file against full model: middle gap {np.median(gap):.3f}, 95% under {np.quantile(gap, 0.95):.3f}", flush=True)
    for f in sorted(out.iterdir()):
        print(f.name, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest(), flush=True)


ap = argparse.ArgumentParser()
ap.add_argument("folder", type=Path)
ap.add_argument("action", choices=["fold", "compare", "member", "merge"])
ap.add_argument("files", nargs="*")
ap.add_argument("--posts", type=Path, help="the CrisisLex folder")
ap.add_argument("--k", type=int, default=0)
ap.add_argument("--base", choices=list(BASES), default="small")
ap.add_argument("--lr", type=float, default=3e-5)
ap.add_argument("--epochs", type=int, default=4)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", default="p.json")
if __name__ == "__main__":
    args = ap.parse_args()
    random.seed(args.seed)
    a_posts = args.posts
    sys.path.insert(0, str(ROOT / "scripts"))
    if args.action != "compare":
        import torch
        torch.manual_seed(args.seed)
        torch.set_num_threads(4)
    {"fold": do_fold, "compare": compare, "member": member, "merge": merge}[args.action](args)
