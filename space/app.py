"""LGM-1 demo Space: a question, its options and a group in; LGM-1's predicted share per option out.

Runs on ZeroGPU (the model loads once on CPU at start; each request borrows a GPU for about a second).
The adapter is read from flashvenom/lgm-1; while that repo is private, set an HF_TOKEN secret on the Space.
"""
import gradio as gr
import spaces
import torch

from lgm.predict import ask, load

model, tok = load(device="cpu")
model.to("cuda")  # ZeroGPU moves it onto the GPU it lends each call

EXAMPLES = [
    ["Generally speaking, would you say that most people can be trusted, or that you need to be very careful in dealing with people?",
     "Most people can be trusted\nNeed to be very careful", "people in Netherlands"],
    ["Generally speaking, would you say that most people can be trusted, or that you need to be very careful in dealing with people?",
     "Most people can be trusted\nNeed to be very careful", "people in Brazil"],
    ["Mission: Impossible or Rear Window: which would they rate higher?", "Mission: Impossible\nRear Window",
     "US moviegoers around 2000: men aged 18-24"],
    ["Would you buy Tylenol Extra Strength, 100 caplets, at $2.19?", "Would buy\nWould not", "US adults living in the Northeast"],
    ["In a work meeting, a colleague calls your plan \"completely insane\". How offensive is that?",
     "Not offensive\nSlightly offensive\nModerately offensive\nVery offensive", "adults aged 50+ worldwide"],
]


@spaces.GPU(duration=20)
def predict(question: str, options_text: str, group: str) -> dict[str, float]:
    options = [o.strip() for o in options_text.splitlines() if o.strip()]
    if not question.strip() or not group.strip():
        raise gr.Error("Write a question and a group.")
    if not 2 <= len(options) <= 10:
        raise gr.Error("Give 2 to 10 options, one per line.")
    return ask(model, tok, question.strip(), options, group.strip())


with gr.Blocks(title="LGM-1", theme=gr.themes.Base(primary_hue="green", neutral_hue="stone",
                                                    font=[gr.themes.GoogleFont("Inter"), "sans-serif"])) as demo:
    gr.Markdown("# LGM-1\nDescribe a group, ask a multiple-choice question, and see the share of that group LGM-1 "
                "expects to pick each option. It answers for groups, not individuals. Wordings close to its training data "
                "work best: \"people in Japan\", \"US adults aged 18-29\", \"women worldwide\".")
    with gr.Row():
        with gr.Column():
            question = gr.Textbox(label="Question", lines=3)
            options = gr.Textbox(label="Options, one per line", lines=4)
            group = gr.Textbox(label="Group", placeholder="people in Japan")
            go = gr.Button("Predict", variant="primary")
        out = gr.Label(label="Predicted share of the group", num_top_classes=10)
    gr.Examples(EXAMPLES, [question, options, group], out, predict, cache_examples=False)
    go.click(predict, [question, options, group], out)
    gr.Markdown("Research preview: trained on public survey and annotation data, two sources of which are non-commercial. "
                "[Report](https://nikshepsvn.github.io/lgm-1/lgm-1.html) · [Weights](https://huggingface.co/flashvenom/lgm-1) · "
                "[Code](https://github.com/nikshepsvn/lgm-1)")

demo.queue(max_size=32).launch()
