"""Train FARO's reader in Adaption AutoScientist.

  python scripts/adaption_train.py check              is the key good? models and past runs; free
  python scripts/adaption_train.py cancel --run ID    stop a run
  python scripts/adaption_train.py models             base models your account can train
  python scripts/adaption_train.py start --model ID --quote N [--learning-rate 1e-4 --epochs 1]
                                                      upload data/adaption.jsonl (scripts/adaption_data.py) and launch ONE round (spends credits)
  python scripts/adaption_train.py status             progress of the last run
  python scripts/adaption_train.py download           save the trained weights to model/

Spending limit: Adaption's API has no cap and gives no price for training. So `start` needs --quote, the price a
person read in the Adaption app, and refuses above LIMIT credits. It trusts that number: it can't check it.

Needs ADAPTION_API_KEY. The trained model ID for Devpost is on the run's results page in the Adaption app.
"""
import argparse
import json
import time
from pathlib import Path

from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "data" / "adaption-run.json"
LIMIT = 15  # credits per run, set by the owner on December 23, 2026

ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["cancel", "check", "models", "start", "status", "download"])
ap.add_argument("--model")
ap.add_argument("--run", help="which run, to cancel or download")
ap.add_argument("--quote", type=float, help="credits the Adaption app says this run costs, only for start")
ap.add_argument("--learning-rate", type=float, help="only for start; without it Adaption chooses")
ap.add_argument("--epochs", type=int, choices=range(1, 6), help="only for start; times it reads the lessons")
a = ap.parse_args()
if a.learning_rate is not None and not 1e-6 <= a.learning_rate <= 1e-3:
    raise SystemExit("Not started. --learning-rate goes from 1e-6 to 1e-3")
if a.action == "start" and not (a.quote is not None and 0 <= a.quote <= LIMIT):
    raise SystemExit(f"Not started. Read the price in the Adaption app and pass --quote; the limit is {LIMIT} credits")
client = Adaption()

if a.action == "cancel":
    r = client.autoscientist.get(a.run)
    print("before", r.id, r.status, f"{r.iterations_completed:g} of {r.max_iterations:g}")
    r = client.autoscientist.cancel(a.run)
    print("now", r.id, r.status, f"{r.iterations_completed:g} of {r.max_iterations:g}")
elif a.action == "check" or (a.action == "status" and not RUN.exists()):
    found = client.autoscientist.list_models().models
    print("the key works;", len(found), "models can be trained")
    for m in found:
        print(" ", m.id, m.api_model_size or "", ",".join(m.training_types))
    for r in client.autoscientist.list(limit=5):
        print("run", r.id, r.model, r.status, f"{r.iterations_completed:g} of {r.max_iterations:g}", "win rate", r.best_win_rate, r.error or "")
elif a.action == "models":
    for m in client.autoscientist.list_models().models:
        print(m.to_dict())
elif a.action == "start":
    if not a.model:
        raise SystemExit("Say which model: --model")
    busy = [r.id for r in client.autoscientist.list(limit=20) if r.status in ("pending", "running")]
    if busy:
        raise SystemExit(f"A run is already going: {busy}")
    columns = {"prompt": "prompt", "completion": "completion"}
    ds = client.datasets.upload_file(ROOT / "data" / "adaption.jsonl", name="faro-double-meaning", processing_mode="raw", column_mapping=columns)
    print("dataset", ds.dataset_id)
    while (s := client.datasets.get_status(ds.dataset_id).status) in ("pending", "running"):
        time.sleep(10)
    if s != "succeeded":
        raise SystemExit(f"dataset ended as {s}")
    print("recipe", client.autoscientist.recommend_hyperparams(dataset_id=ds.dataset_id, model=a.model).to_dict())
    ours = {k: v for k, v in (("learning_rate", a.learning_rate), ("n_epochs", a.epochs)) if v is not None}
    if ours:
        ours["train_on_inputs"] = False  # learn the answer, not our question, which is much longer
    print("ours, over the recipe above", ours or "nothing")
    run = client.autoscientist.create(dataset_id=ds.dataset_id, data_format="instruction", column_mapping=columns,
                                      idempotency_key=f"faro-{ds.dataset_id}", model=a.model, max_iterations=1, **({"hyperparams": ours} if ours else {}))
    RUN.write_text(json.dumps({"dataset_id": ds.dataset_id, "run_id": run.id, "base_model": run.model}, indent=1))
    print("run", run.id, "on", run.model, "rounds", run.max_iterations)
    if run.max_iterations != 1:
        client.autoscientist.cancel(run.id)
        raise SystemExit("More than one round: cancelled")
else:
    rid = a.run or json.loads(RUN.read_text())["run_id"]
    if a.action == "status":
        print(client.autoscientist.get(rid).to_json())
    else:
        out = ROOT / "model" / "faro.tgz"
        out.parent.mkdir(exist_ok=True)
        client.autoscientist.download(rid).write_to_file(out)
        print("saved", out)
