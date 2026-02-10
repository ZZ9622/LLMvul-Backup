
#!/usr/bin/env python3
import json
import sys
import os
import random

def is_valid_func(func):
    if not func or len(func) < 50 or len(func) > 3000:
        return False
    lower = func.lower()
    bad_keywords = ['<html', 'exif', '<?xml', 'tiff', 'content-type', 'image property']
    return not any(bad_kw in lower for bad_kw in bad_keywords)

def clean_and_split(jsonl_path, out_dir, sample_size=200, seed=42):
    vul_samples = []
    nonvul_samples = []

    with open(jsonl_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            try:
                obj = json.loads(line)
                func = obj.get("func", "")
                target = obj.get("target", -1)
                if target not in [0, 1]:
                    continue
                if not is_valid_func(func):
                    continue

                if target == 1:
                    vul_samples.append(obj)
                else:
                    nonvul_samples.append(obj)
            except Exception as e:
                print(f"[WARN] Failed to parse line {i}: {e}")

    print(f"[INFO] Total valid vul: {len(vul_samples)}")
    print(f"[INFO] Total valid nonvul: {len(nonvul_samples)}")

    random.seed(seed)
    vul_sampled = random.sample(vul_samples, min(sample_size, len(vul_samples)))
    nonvul_sampled = random.sample(nonvul_samples, min(sample_size, len(nonvul_samples)))

    os.makedirs(out_dir, exist_ok=True)
    vul_out = os.path.join(out_dir, "primevul_vul.jsonl")
    nonvul_out = os.path.join(out_dir, "primevul_nonvul.jsonl")

    with open(vul_out, "w", encoding="utf-8") as f:
        for item in vul_sampled:
            f.write(json.dumps(item) + "\n")

    with open(nonvul_out, "w", encoding="utf-8") as f:
        for item in nonvul_sampled:
            f.write(json.dumps(item) + "\n")

    print(f"[DONE] Saved {len(vul_sampled)} vul samples → {vul_out}")
    print(f"[DONE] Saved {len(nonvul_sampled)} nonvul samples → {nonvul_out}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python clean_split_sample.py <input_jsonl> <output_dir>")
        sys.exit(1)

    jsonl_path = sys.argv[1]
    out_dir = sys.argv[2]
    clean_and_split(jsonl_path, out_dir)


#python clean_split_sample.py /home/chun7871/lu2025-17-14/chun7871/data/primevul_test.jsonl /home/chun7871/lu2025-17-14/chun7871/cleaned_data