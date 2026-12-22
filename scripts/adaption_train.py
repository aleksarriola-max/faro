"""Train FARO's reader in Adaption AutoScientist.

  python scripts/adaption_train.py models             base models your account can train
  python scripts/adaption_train.py start [--model ID] upload data/train.jsonl and launch the run (spends credits)
  python scripts/adaption_train.py status             progress of the last run
  python scripts/adaption_train.py download           save the trained weights to model/

Needs ADAPTION_API_KEY. The trained model ID for Devpost is on the run's results page in the Adaption app.
"""
import argparse
import json
import time
from pathlib import Path

from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "data" / "adaption-run.json"

ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["models", "start", "status", "download"])
ap.add_argument("--model")
a = ap.parse_args()
client = Adaption()

if a.action == "models":
    for m in client.autoscientist.list_models().models:
        print(m.to_dict())
elif a.action == "start":
    columns = {"prompt": "prompt", "completion": "completion"}
    ds = client.datasets.upload_file(ROOT / "data" / "train.jsonl", name="faro-disaster-mail", processing_mode="raw", column_mapping=columns)
    print("dataset", ds.dataset_id)
    while (s := client.datasets.get_status(ds.dataset_id).status) in ("pending", "running"):
        time.sleep(10)
    if s != "succeeded":
        raise SystemExit(f"dataset ended as {s}")
    kw = {"model": a.model} if a.model else {}
    run = client.autoscientist.create(dataset_id=ds.dataset_id, data_format="instruction", column_mapping=columns,
                                      idempotency_key=f"faro-{ds.dataset_id}", **kw)
    RUN.write_text(json.dumps({"dataset_id": ds.dataset_id, "run_id": run.id, "base_model": run.model}, indent=1))
    print("run", run.id, "on", run.model)
else:
    rid = json.loads(RUN.read_text())["run_id"]
    if a.action == "status":
        print(client.autoscientist.get(rid).to_json())
    else:
        out = ROOT / "model" / "faro.tgz"
        out.parent.mkdir(exist_ok=True)
        client.autoscientist.download(rid).write_to_file(out)
        print("saved", out)
