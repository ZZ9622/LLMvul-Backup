import json
import random

IN_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul_cleaned.jsonl"
OUT_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul1_500.jsonl"
N = 500

with open(IN_PATH, "r", encoding="utf-8") as f:
    lines = f.readlines()

print(f"[INFO] Loaded {len(lines)} non-vul samples.")
subset = random.sample(lines, min(N, len(lines)))

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.writelines(subset)

print(f"[OK] Wrote {len(subset)} samples to {OUT_PATH}")