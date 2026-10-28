"""Check that lgm/predict.py reproduces LGM-1's benchmark scores, on a Modal GPU.

Scores held-out rooms (JSONL rows: source, question, options, group, dist) with the published loading code
and prints the miss (100 x Jensen-Shannon divergence) per source.

Run: modal run scripts/verify_modal.py --rooms <bench.jsonl> --adapter-volume <volume> --adapter-path <path>
"""
import json
from pathlib import Path

import modal

ROOT = Path(__file__).parent.parent
app = modal.App("lgm-1-verify")
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.8.0", "transformers==5.21.0", "peft", "accelerate", "flash-linear-attention", "numpy")
         .add_local_dir(str(ROOT / "lgm"), "/root/lgm"))


@app.function(image=image, gpu="H100", timeout=3600, volumes={"/vol": modal.Volume.from_name("lgm-hf-cache")})
def verify(rooms: list[dict], adapter_path: str) -> dict:
    import os
    import numpy as np
    os.environ["HF_HOME"] = "/vol/hf"
    from lgm.predict import ask_many, load
    model, tok = load(f"/vol/{adapter_path}")
    preds = ask_many(model, tok, [(r["question"], r["options"], r["group"]) for r in rooms])

    def jsd(p, q):
        p, q = np.asarray(p, float), np.asarray(q, float)
        m = (p + q) / 2
        kl = lambda a, b: float(np.sum(np.where(a > 0, a * np.log2(np.clip(a, 1e-12, None) / np.clip(b, 1e-12, None)), 0)))
        return (kl(p, m) + kl(q, m)) / 2
    miss = {}
    for r, p in zip(rooms, preds):
        miss.setdefault(r["source"], []).append(100 * jsd(list(p.values()), r["dist"]))
    return {s: round(float(np.mean(v)), 2) for s, v in miss.items()}


@app.local_entrypoint()
def main(rooms: str, adapter_path: str = "adapters/qwen3.5-9b-base-t18-mix-b-9b/chosen") -> None:
    rows = [json.loads(line) for line in open(rooms)]
    print("miss by source:", verify.remote(rows, adapter_path))
