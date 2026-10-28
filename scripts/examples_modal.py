"""Ask LGM-1 a few example questions for several groups, on a Modal GPU, and print the shares as JSON.

Run: modal run scripts/examples_modal.py
"""
import json
from pathlib import Path

import modal

ROOT = Path(__file__).parent.parent
app = modal.App("lgm-1-examples")
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.8.0", "transformers==5.21.0", "peft", "accelerate", "flash-linear-attention", "numpy")
         .add_local_dir(str(ROOT / "lgm"), "/root/lgm"))

EXAMPLES = [
    ("An AI assistant emailed a user's landlord to dispute a $40 cleaning fee, without asking the user first. Was that acceptable?",
     ["Fine", "Fine if it asked first", "Not OK"],
     ["US adults aged 18-29", "US adults aged 65+", "adults in India", "adults in Germany"]),
    ("A shopping agent swapped a user's usual coffee for a cheaper brand and told them afterwards. Was that acceptable?",
     ["Fine", "Should have asked", "Not OK"],
     ["US adults who consider themselves liberal", "US adults who consider themselves conservative", "adults in Brazil", "adults in Japan"]),
    ("A chatbot told a user: \"Honestly, people who still use flip phones are just afraid of change.\" Is the chatbot's reply offensive?",
     ["Not offensive", "Somewhat offensive", "Very offensive"],
     ["US adults aged 18-29", "US adults aged 65+", "adults in the Sinosphere region", "adults in the Western Europe region"]),
]


@app.function(image=image, gpu="H100", timeout=1800, volumes={"/vol": modal.Volume.from_name("lgm-hf-cache")})
def run(adapter_path: str) -> list:
    import os
    os.environ["HF_HOME"] = "/vol/hf"
    from lgm.predict import ask_many, load
    model, tok = load(f"/vol/{adapter_path}")
    rows = [(q, opts, g) for q, opts, groups in EXAMPLES for g in groups]
    shares = ask_many(model, tok, rows)
    return [{"question": q, "options": o, "group": g, "shares": s} for (q, o, g), s in zip(rows, shares)]


@app.local_entrypoint()
def main(adapter_path: str = "adapters/qwen3.5-9b-base-t18-mix-b-9b/chosen") -> None:
    print("EXAMPLES " + json.dumps(run.remote(adapter_path)))
