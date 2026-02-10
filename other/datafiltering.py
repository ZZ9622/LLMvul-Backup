#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import math
from typing import Dict, Any, Tuple, List
from transformers import AutoTokenizer
import numpy as np

# ----------------------------
# Config
# ----------------------------
MODEL_PATH = "/home/chun7871/gemma"
INPUT_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul_test.jsonl"
OUT_VUL = "/home/chun7871/lu2025-17-14/chun7871/data/primevul_cleaned.jsonl"
OUT_NONVUL = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul_cleaned.jsonl"

MIN_TOKENS = 32
MAX_TOKENS = 2048        # fixed threshold (near your P97), robust against OOM
SOFT_TRUNCATION = True   # truncate long samples instead of dropping

# ----------------------------
# Load tokenizer (local only)
# ----------------------------
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)

# ----------------------------
# Helpers
# ----------------------------
def count_tokens(text: str) -> int:
    return tokenizer(text, return_tensors="pt").input_ids.shape[1]

def truncate_to_max(text: str, max_len: int) -> str:
    # Tokenize with truncation and decode back to string to keep JSONL compatibility
    enc = tokenizer(
        text,
        truncation=True,
        max_length=max_len,
        return_tensors="pt"
    )
    return tokenizer.decode(enc.input_ids[0], skip_special_tokens=True)

def get_text(item: Dict[str, Any]) -> Tuple[str, str]:
    """
    Return (text, which_field) from item. Prefer 'func' then 'text'.
    which_field in {"func", "text"}.
    """
    if item.get("func"):
        return str(item["func"]).strip(), "func"
    if item.get("text"):
        return str(item["text"]).strip(), "text"
    return "", "text"

# ----------------------------
# Pass: filter + soft truncate
# ----------------------------
vul_cleaned: List[Dict[str, Any]] = []
nonvul_cleaned: List[Dict[str, Any]] = []

skipped = {
    "invalid_json": 0,
    "no_target": 0,
    "empty": 0,
    "too_short": 0,
}

stats_before = []   # token lengths before truncation
stats_after = []    # token lengths after truncation (or unchanged if short)

with open(INPUT_PATH, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        try:
            item = json.loads(line)
        except Exception:
            skipped["invalid_json"] += 1
            continue

        target = item.get("target")
        if target not in [0, 1]:
            skipped["no_target"] += 1
            continue

        text, field = get_text(item)
        if not text:
            skipped["empty"] += 1
            continue

        n_tokens = count_tokens(text)
        stats_before.append(n_tokens)

        # Handle long samples
        if n_tokens > MAX_TOKENS:
            if SOFT_TRUNCATION:
                text = truncate_to_max(text, MAX_TOKENS)
                n_tokens = count_tokens(text)
            else:
                # If soft truncation disabled, we would drop; but we keep enabled.
                pass

        # Enforce minimum after potential truncation
        if n_tokens < MIN_TOKENS:
            skipped["too_short"] += 1
            continue

        # Write back possibly truncated text
        item[field] = text
        stats_after.append(n_tokens)

        if target == 1:
            vul_cleaned.append(item)
        else:
            nonvul_cleaned.append(item)

# ----------------------------
# Save results
# ----------------------------
os.makedirs(os.path.dirname(OUT_VUL), exist_ok=True)
os.makedirs(os.path.dirname(OUT_NONVUL), exist_ok=True)

with open(OUT_VUL, "w", encoding="utf-8") as f:
    for x in vul_cleaned:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")

with open(OUT_NONVUL, "w", encoding="utf-8") as f:
    for x in nonvul_cleaned:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")

# ----------------------------
# Report
# ----------------------------
def describe(arr: List[int], name: str):
    if not arr:
        print(f"[{name}] Count=0")
        return
    a = np.array(arr, dtype=np.int32)
    qs = [50, 75, 90, 95, 97, 99]
    print(f"[{name}] Count={a.size}, min={a.min()}, mean={a.mean():.1f}, max={a.max()}")
    for q in qs:
        print(f"  P{q}: {int(np.percentile(a, q))}")

print(f"[OK] Saved: {OUT_VUL} ({len(vul_cleaned)} samples)")
print(f"[OK] Saved: {OUT_NONVUL} ({len(nonvul_cleaned)} samples)")
print("[SKIPPED] Breakdown:")
for k, v in skipped.items():
    print(f"  {k}: {v}")

describe(stats_before, "LEN_BEFORE")
describe(stats_after,  "LEN_AFTER")
print(f"[CONFIG] MIN_TOKENS={MIN_TOKENS}, MAX_TOKENS={MAX_TOKENS}, SOFT_TRUNCATION={SOFT_TRUNCATION}")