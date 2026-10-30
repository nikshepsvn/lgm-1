---
title: LGM-1
emoji: 🟩
colorFrom: green
colorTo: gray
sdk: gradio
sdk_version: 5.49.1
app_file: app.py
python_version: "3.11"
pinned: true
license: other
short_description: Predict how a group of people would answer a question
models:
  - flashvenom/lgm-1
  - Qwen/Qwen3.5-9B-Base
---

Ask how a group of people would answer a multiple-choice question. LGM-1 returns the share of the group it
expects to choose each option. Report: https://nikshepsvn.github.io/lgm-1/lgm-1.html

<!-- To publish (from the repo root; the Space's hardware is set to ZeroGPU in its settings, which needs HF Pro):
     hf repo create flashvenom/lgm-1-demo --repo-type space --space-sdk gradio --private
     hf upload flashvenom/lgm-1-demo space . --repo-type space && hf upload flashvenom/lgm-1-demo lgm lgm --repo-type space -->
