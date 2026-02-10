#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Run L0-norm attribution on a single sample (memory safe).
Filtered prompts >8192 tokens.
Log and plot results to the same dirs as main script.
"""
import os
import sys
import json
import torch
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
from transformers import AutoTokenizer

from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution.attribute import attribute

# --------------------------
# Paths
# --------------------------
MODEL_PATH = "/home/chun7871/gemma"
PLOTS_DIR = "/home/chun7871/lu2025-17-14/chun7871/analysis/plots"
LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
os.makedirs(PLOTS_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

ts = datetime.now().strftime('%Y%m%d_%H%M%S')
log_file = os.path.join(LOG_DIR, f"onesingle_run_{ts}.log")
plot_file = os.path.join(PLOTS_DIR, f"onesingle_plot_{ts}.png")

# --------------------------
# Logging
# --------------------------
class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

log_fp = open(log_file, "w")
sys.stdout = Tee(sys.stdout, log_fp)
sys.stderr = Tee(sys.stderr, log_fp)

# --------------------------
# Sample
# --------------------------
TEST_FUNC = """
void foo(char *s) {
    char buf[100];
    strcpy(buf, s); // potential overflow
}""".strip()

def build_prompt(func):
    return (
        "You are a security auditor. Given the following C/C++ function, "
        "determine if the function is vulnerable (yes/no).\n\n"
        f"Function:\n{func}\n\nAnswer with a single word: yes or no."
    )

# --------------------------
# Scorer class
# --------------------------
class GemmaSingleScorer:
    def __init__(self):
        print("Initializing scorer...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = torch.float16 if "cuda" in self.device else torch.float32

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_PATH, local_files_only=True, use_fast=False
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = ReplacementModel.from_pretrained(
            MODEL_PATH,
            transcoder_set="gemma",
            device=self.device,
            torch_dtype=self.dtype
        )

    def score(self, prompt):
        tokens = self.tokenizer(prompt, return_tensors="pt", truncation=False)
        n_tokens = tokens["input_ids"].shape[1]
        print(f"Token count: {n_tokens}")
        if n_tokens > 8192:
            print("Prompt too long, skipping attribution.")
            return None

        result = attribute(
            model=self.model,
            prompt=prompt,
            batch_size=1,
            offload=None,
            max_n_logits=5,
            desired_logit_prob=0.9,
            max_feature_nodes=20000,
            verbose=True
        )

        # Count nonzero activations as L0-norm
        if isinstance(result, torch.Tensor):
            l0 = torch.count_nonzero(result).item()
        elif hasattr(result, 'graph') and hasattr(result.graph, 'nodes'):
            l0 = len(result.graph.nodes)
        else:
            l0 = 0
        print(f"L0-norm (active features): {l0}")
        return l0

# --------------------------
# Main
# --------------------------
def main():
    print(f"Start time: {datetime.now().isoformat()}")
    prompt = build_prompt(TEST_FUNC)
    scorer = GemmaSingleScorer()
    l0 = scorer.score(prompt)

    if l0 is not None:
        plt.figure()
        plt.bar(["Active Features"], [l0], color='skyblue')
        plt.title("L0-norm Attribution (One Sample)")
        plt.ylabel("Count")
        plt.savefig(plot_file, dpi=150)
        plt.close()
        print(f"Saved plot to {plot_file}")
    print(f"Log saved to {log_file}")

if __name__ == "__main__":
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}")
    finally:
        log_fp.close()