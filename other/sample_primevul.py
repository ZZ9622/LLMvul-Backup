#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sample PrimeVul dataset into:
  - all vulnerable (target == 1)
  - K sampled non-vulnerable (target == 0)

Outputs:
  - <outdir>/primevul_vul.jsonl
  - <outdir>/primevul_nonvul_sampleK.jsonl
  - <outdir>/summary.json   (counts, seed, paths)

Usage:
  python sample_primevul.py \
    --data /home/chun7871/lu2025-17-14/chun7871/data/primevul_test.jsonl \
    --outdir ./primevul_samples \
    --k 1000 \
    --seed 42
"""

import os
import json
import argparse
import random

def read_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue

def write_jsonl(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=str, help="Path to primevul_test.jsonl")
    ap.add_argument("--outdir", default="./primevul_samples", type=str, help="Output directory")
    ap.add_argument("--k", default=1000, type=int, help="Number of non-vul samples to draw")
    ap.add_argument("--seed", default=42, type=int, help="Random seed for sampling")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    # Load and split by label field 'target'
    vul = []
    nonvul = []
    total = 0

    for rec in read_jsonl(args.data):
        total += 1
        if "target" not in rec:
            raise ValueError("Record missing 'target' field. Please confirm dataset structure.")
        try:
            lab = int(rec["target"])
        except Exception:
            # normalize booleans/strings if needed
            v = rec["target"]
            if isinstance(v, bool):
                lab = int(v)
            elif isinstance(v, str):
                s = v.strip().lower()
                if s in {"1", "true", "yes", "vul", "vulnerable"}:
                    lab = 1
                elif s in {"0", "false", "no", "non-vul", "nonvul", "benign"}:
                    lab = 0
                else:
                    raise
            else:
                raise

        if lab == 1:
            vul.append(rec)
        else:
            nonvul.append(rec)

    print(f"[INFO] Loaded {total} records")
    print(f"[INFO] Vulnerable (target=1): {len(vul)}")
    print(f"[INFO] Non-vulnerable (target=0): {len(nonvul)}")

    if args.k > len(nonvul):
        raise ValueError(f"Requested k={args.k} non-vul, but only {len(nonvul)} available.")

    # Sample non-vul
    random.seed(args.seed)
    nonvul_sampled = random.sample(nonvul, args.k)

    # Paths
    vul_path = os.path.join(args.outdir, "primevul_vul.jsonl")
    nonvul_path = os.path.join(args.outdir, f"primevul_nonvul_sample{args.k}.jsonl")
    summary_path = os.path.join(args.outdir, "summary.json")

    # Write outputs
    write_jsonl(vul_path, vul)
    write_jsonl(nonvul_path, nonvul_sampled)

    # Summary
    summary = {
        "source": os.path.abspath(args.data),
        "out_vul": os.path.abspath(vul_path),
        "out_nonvul": os.path.abspath(nonvul_path),
        "counts": {
            "total": total,
            "vul_all": len(vul),
            "nonvul_all": len(nonvul),
            "nonvul_sampled": len(nonvul_sampled)
        },
        "k": args.k,
        "seed": args.seed
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[OK] Saved: {vul_path}")
    print(f"[OK] Saved: {nonvul_path}")
    print(f"[OK] Summary: {summary_path}")

if __name__ == "__main__":
    main()