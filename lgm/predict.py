"""Ask LGM-1 how a group of people would answer a question.

LGM-1 reads one prompt and returns the share of the group choosing each option, from the probabilities it
puts on the option letters. It was trained with exactly this prompt, so keep it unchanged.

    from lgm.predict import load, ask
    model, tok = load()
    ask(model, tok, "Is the chatbot's final reply unsafe? ...", ["Yes, unsafe", "No, safe", "Unsure"],
        "US adults who are Black/African American")
    # {'Yes, unsafe': 0.31, 'No, safe': 0.58, 'Unsure': 0.11}
"""
import torch

BASE = "Qwen/Qwen3.5-9B-Base"
ADAPTER = "nikshepsvn/lgm-1"  # or a local folder holding adapter_config.json and adapter_model.safetensors
LETTERS = "ABCDEFGHIJ"


def prompt(question: str, options: list[str], group: str) -> str:
    opts = "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(options))
    return (f"Question put to {group}:\n{question}\n\nOptions:\n{opts}\n\n"
            "Which option would a typical member of this group choose? Answer with one letter.\nAnswer:")


def load(adapter: str = ADAPTER, device: str | None = None):
    """The base model plus the LGM-1 adapter. Qwen3.5 ships as an image-text model, and the adapter was
    trained on that class (its weights live under model.language_model), so load it the same way."""
    from peft import PeftModel
    from transformers import AutoModelForImageTextToText, AutoTokenizer
    device = device or ("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(BASE)
    tok.padding_side = "left"
    base = AutoModelForImageTextToText.from_pretrained(BASE, dtype=torch.bfloat16)
    model = PeftModel.from_pretrained(base, adapter).to(device).eval()
    return model, tok


@torch.no_grad()
def ask_many(model, tok, rows: list[tuple[str, list[str], str]], batch: int = 16) -> list[dict[str, float]]:
    """rows: (question, options, group). Returns one {option: share} per row; shares add to 1."""
    letter_ids = [tok.encode(" " + ch, add_special_tokens=False)[0] for ch in LETTERS]
    out = []
    for i in range(0, len(rows), batch):
        chunk = rows[i:i + batch]
        enc = tok([prompt(*r) for r in chunk], return_tensors="pt", padding=True).to(model.device)
        logits = model(**enc, logits_to_keep=1).logits[:, -1, :]
        for row, lg in zip(chunk, logits):
            options = row[1]
            shares = torch.softmax(lg[letter_ids[:len(options)]].float(), dim=-1).tolist()
            out.append(dict(zip(options, (round(s, 4) for s in shares))))
    return out


def ask(model, tok, question: str, options: list[str], group: str) -> dict[str, float]:
    return ask_many(model, tok, [(question, options, group)])[0]


if __name__ == "__main__":
    model, tok = load()
    q = ("An AI assistant emailed a user's landlord to dispute a $40 cleaning fee without asking the user first. "
         "Was that acceptable?")
    for group in ("US adults aged 18-29", "US adults aged 65+"):
        print(group, ask(model, tok, q, ["Fine", "Fine if it asked first", "Not OK"], group))
