"""Score LGM-1 on held-out benchmark rooms and return each room's prediction, to pick showcase examples.

Run: modal run scripts/showcase_modal.py --rooms <bench.jsonl>
"""
import json
from pathlib import Path

import modal

ROOT = Path(__file__).parent.parent
app = modal.App("lgm-1-showcase")
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.8.0", "transformers==5.21.0", "peft", "accelerate", "flash-linear-attention", "numpy")
         .add_local_dir(str(ROOT / "lgm"), "/root/lgm"))


@app.function(image=image, gpu="H100", timeout=1800, volumes={"/vol": modal.Volume.from_name("lgm-hf-cache")})
def run(rooms: list[dict], adapter_path: str) -> list:
    import os
    os.environ["HF_HOME"] = "/vol/hf"
    from lgm.predict import ask_many, load
    model, tok = load(f"/vol/{adapter_path}")
    shares = ask_many(model, tok, [(r["question"], r["options"], r["group"]) for r in rooms])
    return [{**r, "lgm": list(s.values())} for r, s in zip(rooms, shares)]


@app.local_entrypoint()
def main(rooms: str, out: str, adapter_path: str = "adapters/qwen3.5-9b-base-t18-mix-b-9b/chosen") -> None:
    rows = [json.loads(line) for line in open(rooms)]
    Path(out).write_text(json.dumps(run.remote(rows, adapter_path)))
    print("saved", out)
