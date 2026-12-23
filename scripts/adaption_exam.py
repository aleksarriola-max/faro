"""The exam for the model trained with Adaption: the same messages our own reader answered, and the untrained base to compare.

  python scripts/adaption_exam.py ask REAL_FOLDER --adapter DIR|none --shard 0 --of 4 --out FILE     needs torch, transformers, peft
  python scripts/adaption_exam.py score REAL_FOLDER FILE...                                          prints totals only

It reads part D of data/tricky.txt and the 1,030 real messages of data/real_test_labels.txt. None of them was in the lessons.
"""
import argparse
import csv
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
BASE = "Qwen/Qwen3.5-4B"


def exam(folder: Path) -> list[dict]:
    out = []
    for i, x in enumerate(y for y in (ROOT / "data/tricky.txt").read_text().splitlines() if y.startswith("D|")):
        _, danger, death, right, text = x.split("|", 4)
        out.append({"id": f"D{i}", "text": text, "hurt": danger == "up", "death": death == "yes", "right": right.split(",")})
    label = dict(x.split() for x in (ROOT / "data/real_test_labels.txt").read_text().splitlines() if x and x[0] != "#")
    kind = {"H": ["help", "medical"], "M": ["help", "medical"], "S": ["search"], "O": ["offer"], "X": ["other"]}
    for r in csv.DictReader(open(folder / "disaster_response_test.csv", encoding="utf-8-sig")):
        code = label.pop(r["id"], None)
        if code:
            out.append({"id": f"R{r['id']}", "text": r["message"], "hurt": "+" in code, "death": None, "right": kind.get(code[0])})
    return out


def ask(a):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from adaption_data import prompt
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16, low_cpu_mem_usage=True)
    if a.adapter != "none":
        from peft import PeftModel
        found = next(Path(a.adapter).rglob("adapter_config.json")).parent
        model = PeftModel.from_pretrained(model, found).merge_and_unload()
    model.eval()
    todo, t0 = exam(a.folder)[a.shard::a.of], time.time()
    with open(a.out, "w") as f:
        for n, q in enumerate(todo):
            try:
                ids = tok.apply_chat_template([{"role": "user", "content": prompt(q["text"])}], add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=True)
            except TypeError:
                ids = tok.apply_chat_template([{"role": "user", "content": prompt(q["text"])}], add_generation_prompt=True, return_tensors="pt", return_dict=True)
            with torch.inference_mode():
                y = model.generate(**ids, max_new_tokens=40, do_sample=False)
            f.write(json.dumps({"id": q["id"], "answer": tok.decode(y[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)}) + "\n")
            f.flush()
            if n in (0, 5) or n % 50 == 0:
                print(n, "of", len(todo), f"{time.time() - t0:.0f} s", flush=True)


def read(answer: str) -> dict | None:
    m = re.search(r"\{.*?\}", answer, re.S)
    try:
        x = json.loads(m.group(0))
        return {"intent": str(x["intent"]), "hurt": x["hurt"] is True, "death": x["death"] is True}
    except (AttributeError, ValueError, KeyError, TypeError):
        return None


def score(a):
    got = {r["id"]: read(r["answer"]) for f in a.files for r in map(json.loads, open(f))}
    n = {"double meaning, part D": Counter(), "real messages": Counter()}
    for q in exam(a.folder):
        if q["id"] not in got:
            continue
        c, g = n["double meaning, part D" if q["id"][0] == "D" else "real messages"], got[q["id"]]
        c["messages"] += 1
        if g is None:
            c["not a valid answer"] += 1
            g = {"intent": "", "hurt": False, "death": False}
        c["hurt"] += q["hurt"]
        c["hurt, marked"] += q["hurt"] and g["hurt"]
        c["fine, marked as hurt"] += not q["hurt"] and g["hurt"] and not q["death"]
        if q["death"] is not None:
            c["deaths"] += q["death"]
            c["deaths, seen"] += q["death"] and g["death"]
            c["death by mistake"] += not q["death"] and g["death"]
            c["with a harmful mistake"] += (q["hurt"] and not g["hurt"]) or (q["death"] and not g["death"]) or (not q["death"] and (g["death"] or (g["hurt"] and not q["hurt"])))
        if q["right"]:
            c["with an intent"] += 1
            c["understood"] += g["intent"] in q["right"] or bool(q["death"])
    print(json.dumps(n, indent=1))


ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["ask", "score"])
ap.add_argument("folder", type=Path)
ap.add_argument("files", nargs="*")
ap.add_argument("--adapter", default="none")
ap.add_argument("--shard", type=int, default=0)
ap.add_argument("--of", type=int, default=1)
ap.add_argument("--out", default="answers.jsonl")
if __name__ == "__main__":
    args = ap.parse_args()
    (ask if args.action == "ask" else score)(args)
