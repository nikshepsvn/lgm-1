"""Upload LGM-1 to a private Hugging Face model repo: the model card, the adapter, the code and the results.

Run: hf auth login, then: python scripts/push_hf.py <adapter folder> [--repo user/lgm-1]
"""
import argparse
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).parent.parent


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("adapter", help="folder with adapter_config.json and adapter_model.safetensors")
    args.add_argument("--repo", default=None, help="defaults to <your username>/lgm-1")
    a = args.parse_args()
    api = HfApi()
    repo = a.repo or f"{api.whoami()['name']}/lgm-1"
    api.create_repo(repo, private=True, exist_ok=True)
    api.upload_folder(repo_id=repo, folder_path=a.adapter, allow_patterns=["adapter_config.json", "adapter_model.safetensors"],
                      commit_message="LGM-1 adapter (Qwen3.5-9B-Base, LoRA r64)")
    api.upload_folder(repo_id=repo, folder_path=str(ROOT), allow_patterns=["README.md", "LICENSE.md", "requirements.txt", "lgm/*.py", "results/*.json"],
                      commit_message="Model card, inference code and results")
    print(f"https://huggingface.co/{repo} (private)")


if __name__ == "__main__":
    main()
